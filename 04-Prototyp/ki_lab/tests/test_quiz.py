import json
import tempfile
import unittest
from pathlib import Path

import manage
from analysis import export_bundle, summarize
from lab import Lab, Problem, load_materials


class QuizTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.now = 1000
        self.lab = Lab(
            self.path / "db", clock=lambda: self.now, api_key="", materials=""
        )
        self.addCleanup(self.lab.close)

    def test_sequences_and_score(self):
        for group in range(1, 5):
            token = self.lab.create(group)["token"]
            for index in range(2):
                view = self.lab.start(token, True, "wenig", "oft")
                self.assertEqual(view["remaining_seconds"], 480)
                self.assertNotIn("scores", view)
                self.assertNotIn('"correct"', json.dumps(view))
                case = self.lab.materials["cases"][view["case"]["id"]]
                answers = [q["correct"] for q in case["questions"]]
                draft = {"plan": json.dumps(answers[:3]), "risks": ""}
                with self.assertRaises(Problem):
                    self.lab.finish_plan(token, dict(draft, plan="[0,4,1]"))
                self.lab.finish_plan(token, draft)
                self.now += 30
                final = self.lab.submit(
                    token, dict(draft, risks=json.dumps(answers[3:]))
                )
                if not index:
                    self.assertNotIn("scores", final)
            self.assertEqual([s["points"] for s in final["scores"]], [6, 6])
            with self.assertRaises(Problem):
                self.lab.reflect(token, {"unknown": "wrong"})
            self.lab.reflect(token, {k: q[1][0] for k, q in final["survey"].items()})
        records = self.lab.raw()
        self.assertFalse(export_bundle(records, True)["ratings_template"])
        self.assertEqual(
            len(summarize(records, include_pilots=True)["quiz"]["pairs"]), 4
        )

    def test_timeout_and_materials(self):
        token = self.lab.create()["token"]
        self.lab.start(token, True, "viel", "oft")
        self.lab.save(token, {"plan": "[0,null,null]", "risks": ""})
        self.now += 480
        self.assertEqual(self.lab.view(token)["rounds"][0]["status"], "timed_out")
        source = self.path / "bad.json"
        item = self.lab.materials["cases"]["A"]["questions"][0]
        for key, value in (("id", "cost"), ("correct", True), ("correct", 4)):
            original = item[key]
            item[key] = value
            source.write_text(json.dumps(self.lab.materials))
            with self.assertRaises(Problem):
                load_materials(source)
            item[key] = original
        item["options"].pop()
        source.write_text(json.dumps(self.lab.materials))
        with self.assertRaises(Problem):
            load_materials(source)

    def test_mixed_protocols_separate_time_and_points(self):
        legacy = Lab(
            self.path / "old", materials=Path(__file__).with_name("legacy.json")
        )
        self.addCleanup(legacy.close)
        legacy.create()
        self.lab.create()
        report = summarize(self.lab.raw() + legacy.raw(), include_pilots=True)
        self.assertEqual(report["invited"], 1)
        self.assertEqual(report["legacy"]["invited"], 1)

    def test_missing_saved_limit_uses_legacy_default_in_browser(self):
        script = (Path(__file__).parents[1] / "web/app.js").read_text(encoding="utf8")
        self.assertIn(
            "state ? state.config?.limit_seconds : health.limit_seconds", script
        )

    def test_export_wrong_answers_and_timeouts(self):
        token = self.lab.create()["token"]
        self.lab.start(token, True, "wenig", "oft")
        self.lab.finish_plan(token, {"plan": "[1,2,0]", "risks": ""})
        self.lab.submit(token, {"plan": "[1,2,0]", "risks": "[3,1,2]"})
        self.lab.start(token)
        self.lab.finish_plan(token, {"plan": "[3,0,2]", "risks": ""})
        self.lab.save(token, {"plan": "[3,0,2]", "risks": "[1,2,3]"})
        self.now += 480
        view = self.lab.view(token)
        self.assertEqual([s["points"] for s in view["scores"]], [6, 5])
        target = self.path / "export"
        manage.main(
            [
                "--db",
                str(self.path / "db"),
                "export",
                "--include-pilots",
                "--out",
                str(target),
            ]
        )
        report = json.loads((target / "private/quiz.json").read_bytes())
        self.assertEqual(report["pairs"], [])
        self.assertEqual(report["rounds"][1]["status"], "timed_out")
        self.assertFalse(report["rounds"][1]["correct"]["cost"])
