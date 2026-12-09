import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from lab import Lab
from server import make_server


class HttpServerCase(unittest.TestCase):
    materials = ""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lab = Lab(Path(self.tmp.name) / 'db', api_key='', materials=self.materials)
        self.server = make_server(self.lab, port=0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = 'http://127.0.0.1:' + str(self.server.server_port)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.lab.close()
        self.tmp.cleanup()

    def request(self, path, body=None, token='', **headers):
        if body is not None and path in ('/api/start','/api/save','/api/plan','/api/submit','/api/ai') and '_context' not in body:
            view = self.lab.view(token)
            target = next(r for r in view['rounds'] if r['status'] in ('ready','active'))
            body = {**body, '_context':{'case_id':target['case_id'],'stage':target['stage']}}
        request = urllib.request.Request(self.url + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token, **headers})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()

class QuizHttpTests(HttpServerCase):
    def test_concurrent_pilot_saves_and_reconnect(self):
        from concurrent.futures import ThreadPoolExecutor

        users = 30
        barrier = threading.Barrier(users, timeout=30)

        def participate(index):
            token = self.lab.create(group=1, pilot=True)['token']
            started = self.lab.start(token, consent=True, pm_experience='wenig', ai_experience='oft')
            active = next(r for r in started['rounds'] if r['status'] == 'active')
            context = {'case_id': active['case_id'], 'stage': active['stage']}
            draft = {'plan': json.dumps([index % 4, (index // 4) % 4, index // 16]),
                     'risks': '', '_context': context}
            barrier.wait()
            self.assertEqual(self.request('/api/save', draft, token)[0], 200)
            status, clock = self.request('/api/clock', token=token)
            self.assertEqual(status, 200)
            self.assertLess(len(clock), len(json.dumps(started)))
            status, body = self.request('/api/session', token=token)
            self.assertEqual(status, 200)
            saved = json.loads(body)['rounds'][0]['draft']
            self.assertEqual(json.loads(saved['plan']), json.loads(draft['plan']))
            self.assertEqual(self.request('/api/plan', draft, token)[0], 200)
            self.assertEqual(self.request('/api/save', draft, token)[0], 409)
            final = dict(draft, risks=draft['plan'], _context=dict(context, stage='risks'))
            self.assertEqual(self.request('/api/submit', final, token)[0], 200)
            self.assertEqual(self.request('/api/submit', final, token)[0], 409)
            self.assertIsNone(self.lab.clock_status(token)['case_id'])

        with ThreadPoolExecutor(max_workers=users) as pool:
            list(pool.map(participate, range(users)))

    def test_only_public_assets_can_be_revalidated(self):
        for path in ('/app.js','/style.css'):
            with urllib.request.urlopen(self.url+path) as response:
                tag = response.headers['ETag']
                self.assertTrue(tag)
            self.assertEqual(self.request(path, **{'If-None-Match': tag}), (304, b''))
        with urllib.request.urlopen(self.url+'/api/health') as response:
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
            self.assertNotIn('ETag', response.headers)

    def test_clock_requires_auth_and_limits_response(self):
        self.assertEqual(self.request('/api/clock')[0], 401)
        token = json.loads(self.request('/api/pilot', {'group': 1})[1])['token']
        status, body = self.request('/api/clock', token=token)
        self.assertEqual(status, 200)
        self.assertEqual(set(json.loads(body)), {'case_id', 'stage', 'remaining_seconds'})
        self.assertGreaterEqual(self.server.request_queue_size, 64)

    def test_new_pilot_uses_quiz_and_hides_answers(self):
        token = json.loads(self.request('/api/pilot', {'group': 1})[1])['token']
        status, body = self.request('/api/start', {
            'consent': True, 'pm_experience': 'wenig', 'ai_experience': 'oft'}, token)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['config']['limit_seconds'], 480)
        self.assertNotIn('correct', body.decode())
        self.assertEqual(self.request('/api/ai', {'question': 'Hilfe'}, token)[0], 403)
        incomplete = {'plan': '[1,null,0]', 'risks': ''}
        self.assertEqual(self.request('/api/plan', incomplete, token)[0], 400)
        draft = {'plan': '[1,2,0]', 'risks': ''}
        self.assertEqual(self.request('/api/plan', draft, token)[0], 200)
        self.assertEqual(self.request('/api/save', incomplete, token)[0], 409)
        self.assertEqual(self.request('/api/submit', dict(draft, risks='[3,1,2]'), token)[0], 200)
        self.assertNotIn('scores', json.loads(self.request('/api/export', token=token)[1]))


class HttpTests(HttpServerCase):
    materials = Path(__file__).with_name('legacy.json')

    def test_participant_flow_and_download(self):
        status, body = self.request('/api/pilot', {'group': 1, 'pilot': False})
        self.assertEqual(status, 201)
        token = json.loads(body)['token']
        status, body = self.request('/api/session', token=token)
        self.assertTrue(json.loads(body)['pilot'])
        self.assertIsNone(json.loads(body)['case'])
        self.assertEqual(self.request('/api/start', {'consent': True, 'quote_consent': True, 'pm_experience': 'keine', 'ai_experience': 'nie'}, token)[0], 200)
        self.assertEqual(self.request('/api/ai', {'question': 'Plan'}, token)[0], 403)
        self.assertEqual(self.request('/api/plan', {'plan': 'Basis', 'risks': ''}, token)[0], 200)
        self.assertEqual(self.request('/api/submit', {'plan': 'Basis', 'risks': 'Analyse'}, token)[0], 200)
        status, body = self.request('/api/export', token=token)
        self.assertEqual(status, 200)
        exported = json.loads(body)
        self.assertTrue(exported['quote_consent'])
        self.assertEqual(exported['rounds'][0]['final']['plan'], 'Basis')

    def test_no_private_files_or_bulk_export(self):
        for path in ('/lab.py', '/cases.json', '/prompt.txt', '/data/lab.db', '/docs/scoring.md', '/api/admin', '/../../lab.py'):
            self.assertEqual(self.request(path)[0], 404, path)
        self.assertEqual(self.request('/api/session')[0], 401)

    def test_cross_origin_mutation_rejected(self):
        self.assertEqual(self.request('/api/pilot', {'group': 1}, Origin='https://evil.example')[0], 403)

    def test_malformed_json_is_400(self):
        request = urllib.request.Request(self.url + '/api/pilot', data=b'{bad', headers={'Content-Type':'application/json'})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request)
        self.assertEqual(caught.exception.code, 400)

    def test_second_server_cannot_share_study_port(self):
        duplicate = None
        try:
            with self.assertRaises(OSError):
                duplicate = make_server(self.lab, port=self.server.server_port)
        finally:
            if duplicate:
                duplicate.server_close()

    def policy(self, server):
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen('http://127.0.0.1:' + str(server.server_port) + '/') as response:
                return response.headers['Content-Security-Policy']
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_framing_is_forbidden_by_default(self):
        self.assertIn("frame-ancestors 'none';", self.policy(make_server(self.lab, port=0)))

    def test_an_allowed_local_page_may_frame_the_lab(self):
        allowed = ['http://localhost:8501', 'http://127.0.0.1:8501']
        policy = self.policy(make_server(self.lab, port=0, frame_ancestors=allowed))
        self.assertIn('frame-ancestors http://localhost:8501 http://127.0.0.1:8501;', policy)
        self.assertNotIn("'none'; base-uri", policy)

    def test_only_pages_on_this_computer_may_frame_the_lab(self):
        for origin in ('https://evil.example', 'http://192.168.1.5:8501', 'http://localhost',
                       'http://localhost:8501/x', "http://localhost:8501; script-src *", '*'):
            with self.assertRaises(ValueError, msg=origin):
                make_server(self.lab, port=0, frame_ancestors=[origin]).server_close()

    def test_web_ui_guards_download_for_shared_study_computers(self):
        status, body = self.request('/app.js')
        self.assertEqual(status, 200)
        script = body.decode('utf-8')
        # Formal study sessions must not render the local download button onto a shared computer.
        self.assertNotIn('<button id="export" class="full-width">Eigene Aufzeichnung herunterladen', script)
        self.assertNotIn('id="next">Zweite Runde starten →</button><button id="export">', script)
        self.assertIn('state.pilot ?', script)
        self.assertIn('geteilte', script.lower())
        # Leaving a session clears any leftover draft backups in sessionStorage.
        self.assertIn("startsWith('pm-draft-')", script)


if __name__ == '__main__':
    unittest.main()
