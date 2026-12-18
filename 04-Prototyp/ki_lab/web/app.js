'use strict';
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
// The service the AI requests go to (OPENAI_BASE_URL of the lab, frozen in the configuration).
const aiHost = () => new URL(state.config.api).hostname;
const hash = new URLSearchParams(location.hash.slice(1));
let token = hash.get('session') || sessionStorage.getItem('pm-token') || '';
let state = null, health = null, dirty = false, saveTimer, saveChain = Promise.resolve(), tick, poll, deadline = 0, generation = 0;
const error = message => { $('error').textContent = message; $('error').hidden = !message; };
const active = () => state?.rounds.find(r => r.status === 'active');
const backupKey = () => 'pm-draft-' + token + '-' + active()?.case_id + '-' + active()?.stage;
// Native confirm is blocked in the sandboxed Streamlit frame.
function askBefore(message, action) {
  const dialog = document.createElement('dialog');
  dialog.id = 'lab-confirm';
  dialog.setAttribute('aria-labelledby', 'lab-question');
  dialog.innerHTML = '<p id="lab-question"></p><div class="toolbar"><button id="lab-cancel" autofocus>Abbrechen</button><button id="lab-ok" class="primary"></button></div>';
  dialog.querySelector('p').textContent = message;
  dialog.querySelector('#lab-ok').textContent = action;
  document.body.append(dialog);
  return new Promise(resolve => {
    const current = generation;
    $('lab-cancel').onclick = () => dialog.close();
    $('lab-ok').onclick = () => dialog.close('ok');
    dialog.onclose = () => {
      dialog.remove();
      resolve(dialog.returnValue === 'ok' && generation === current);
    };
    dialog.showModal();
  });
}

function context() { const r = state?.rounds.find(r=>r.status==='active' || r.status==='ready'); return r ? {case_id:r.case_id,stage:r.stage} : null; }
async function api(path, body, sessionToken=token, signal) {
  if(body && ['start','save','plan','submit','ai'].includes(path)) body={...body,_context:body._context || context()};
  const response = await fetch('/api/' + path, {signal, method: body === undefined ? 'GET' : 'POST',
    headers: {'Content-Type':'application/json', 'Authorization':'Bearer ' + sessionToken},
    ...(body === undefined ? {} : {body:JSON.stringify(body)})});
  const value = await response.json();
  if (!response.ok) throw new Error(value.error || 'Anfrage fehlgeschlagen.');
  return value;
}
function download(name, value) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2)], {type:'application/json'}));
  const link = document.createElement('a'); link.href = url; link.download = name; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function bind(id, action) { $(id)?.addEventListener('click', async event => { event.preventDefault(); error(''); try { await action(); } catch (err) { error(err.message); } }); }
function nav(step) { ['prep','first','second','reflect'].forEach((s,i) => $('nav-' + s).classList.toggle('selected', i === step)); }
function roundDuration() {
  const saved = state ? state.config?.limit_seconds : health.limit_seconds;
  const seconds = Number.isInteger(saved) && saved > 0 ? saved : 25 * 60;
  const minutes = Math.floor(seconds / 60), rest = seconds % 60;
  if (!minutes) return `${rest} s`;
  return rest ? `${minutes} min ${rest} s` : `${minutes} min`;
}
function hero() { return `<section class="hero"><div><p class="eyebrow">Mensch · Methode · Maschine</p><h1>Was verändert KI<br>im <em>Projektmanagement?</em></h1><p class="lead">Zwei Arbeitsweisen. Ein nachvollziehbarer Vergleich. Untersuchen Sie, wie KI Zeit, Qualität und menschliche Entscheidungen beeinflusst.</p></div><div class="experiment-art" aria-label="Manuelle Arbeit und KI-Assistenz werden verglichen"><div class="art-top"><span>DAS EXPERIMENT</span><span>01 / 02</span></div><div class="art-flow"><div class="art-node"><strong>Mensch</strong>manuell planen</div><span>↔</span><div class="art-node"><strong>Mensch + KI</strong>prüfen & entscheiden</div></div><div class="art-result">ZEIT &nbsp; / &nbsp; QUALITÄT &nbsp; / &nbsp; VERANTWORTUNG</div></div></section><div class="stats"><div class="stat"><strong>02</strong><span>Arbeitsweisen<br>im Vergleich</span></div><div class="stat"><strong>${roundDuration()}</strong><span>je Runde<br>für beide Blöcke</span></div><div class="stat"><strong>${isQuiz() ? '18–20 min' : '~70 min'}</strong><span>inkl. Einführung<br>und Reflexion</span></div></div>`; }
function isQuiz() {
  return (state ? state.config : health).protocol_version === 'quiz-1';
}
function practice() {
  if (isQuiz()) return `<details><summary>Übung öffnen · nicht gewertet</summary>
    ${choiceGroup('practice',state.practice,null)}
    <details><summary>Auflösung</summary>${esc(state.practice.solution)}</details></details>`;
  return `<details><summary>Übung öffnen · nicht gewertet</summary><p class="small">${esc(state.practice.text)}</p><label for="practice">Ihr Übungsentwurf</label><textarea id="practice" class="practice-box" placeholder="U1 … / U2 … / Risiko …"></textarea><details><summary>Lösung nach der Übung ansehen</summary><p class="small">${esc(state.practice.solution)}</p></details></details>`; }
function intro() {
  nav(0);
  $('app').innerHTML = hero() + `<div class="grid-two"><section class="card"><p class="card-number">01 — SO FUNKTIONIERT ES</p><h2>Planen. Hinterfragen. Entscheiden.</h2><ol class="steps"><li><span>1</span><p>Vorbereiten & üben<br><small>Regeln lesen und die Oberfläche kennenlernen.</small></p></li><li><span>2</span><p>Zwei Fälle bearbeiten<br><small>${isQuiz() ? 'Je sechs Fragen mit vier Optionen. Eine Antwort ist richtig.' : 'Basisplan und Änderungsanalyse.'}</small></p></li><li><span>3</span><p>Arbeitsweise reflektieren<br><small>Was hat geholfen? Was musste geprüft werden?</small></p></li></ol><div class="note">Es wird die Arbeitsweise untersucht, nicht Ihre persönliche Leistung. Auch Fehler und unvollständige Ergebnisse sind wertvolle Beobachtungen.</div>${state ? practice() : ''}</section><section class="card"><p class="card-number">02 — IHR STUDIENRAUM</p><h2>${state ? 'Bereit für die erste Runde?' : 'Prototyp erkunden'}</h2>${state ? setupForm() : `<p class="muted small">Der offene Einstieg erstellt ausschließlich eine Pilot-Sitzung. Für die formale Studie erhalten Sie einen persönlichen Einladungslink von der Studienleitung.</p><label for="group">Ablauf für diesen Pilot</label><select id="group"><option value="1">1 · Manuell A → KI B</option><option value="2">2 · KI B → Manuell A</option><option value="3">3 · Manuell B → KI A</option><option value="4">4 · KI A → Manuell B</option></select><div class="actions"><button class="primary full-width" id="create">Pilot-Sitzung öffnen →</button></div>`}<p class="note ${health.ai_configured ? '' : 'warning'}">${health.ai_configured ? 'KI-Verbindung konfiguriert. Erfolgreichen Live-Pilot vor der formalen Studie prüfen.' : 'KI noch nicht konfiguriert. Manuelle Bearbeitung ist möglich; KI-Anfragen zeigen einen protokollierten Fehler, keine simulierte Antwort.'}</p></section></div>`;
  bind('create', async () => { const result = await api('pilot', {group:Number($('group').value)}); token = result.token; sessionStorage.setItem('pm-token',token); location.hash = 'session=' + token; await load(); });
  bind('start', async () => {
    state = await api('start', {consent:$('consent').checked, quote_consent:Boolean($('quote-consent')?.checked), pm_experience:$('pm').value, ai_experience:$('ai').value});
    render();
  });
}
function setupForm() { return `<p class="small muted">Kennung: <strong>${esc(state.participant)}</strong>. Freiwillige Teilnahme. Abbruch ist jederzeit durch Schließen möglich; die Zeit läuft weiter und vorhandene Teilstände bleiben erhalten. Für Löschung wenden Sie sich mit Ihrer Kennung an die Studienleitung.</p><div class="row"><div><label for="pm">PM-Erfahrung</label><select id="pm"><option value="">Bitte auswählen</option><option value="keine">Keine</option><option value="wenig">Wenig</option><option value="viel">Viel</option></select></div><div><label for="ai">KI-Nutzung</label><select id="ai"><option value="">Bitte auswählen</option><option value="nie">Nie</option><option value="selten">Selten</option><option value="oft">Oft</option></select></div></div><details><summary>Teilnahme- und Datenhinweise</summary><p class="small">Gespeichert werden anonyme Kennung, Erfahrungskategorien, Zeitstempel, Entwürfe, Antworten, KI-Dialoge und Reflexion. Bei KI-Nutzung werden Fallmaterial, Entwurf und Frage an den KI-Dienst ${esc(aiHost())} übermittelt. Keine Namen, Kontakte oder vertraulichen Daten eingeben. Die Studienleitung erklärt vor der formalen Teilnahme Zweck, Aufbewahrung, Kontakt und Löschfrist. Keine externe Recherche; normaler Taschenrechner erlaubt. Pro Person nur ein Browser-Tab.</p></details><label class="consent"><input type="checkbox" id="consent"><span>Ich habe die Hinweise gelesen und stimme der protokollierten Teilnahme und der beschriebenen KI-Verarbeitung zu.</span></label><label class="consent"><input type="checkbox" id="quote-consent"><span>Gekürzte, anonyme Zitate aus meiner Reflexion dürfen im Bericht stehen (freiwillig).</span></label><button class="primary full-width" id="start">Erste Runde starten · Zeit beginnt →</button>`; }
function material(c) { return `<section class="card materials"><p class="card-number">FALL ${esc(c.id)} · MATERIALIEN</p><h2>${esc(c.title)}</h2><p class="small muted">${esc(c.subtitle)}</p><p class="small">${esc(c.brief)}</p><details open><summary>Rahmenbedingungen</summary><ul>${c.rules.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></details><details open><summary>Arbeitspakete · Aufgabe 1</summary><div class="table-wrap"><table><thead><tr><th>Paket</th><th>Tage</th><th>Ressource</th><th>Nach</th></tr></thead><tbody>${c.packages.map(p=>`<tr><td><strong>${esc(p.id)}</strong><br>${esc(p.name)}</td><td>${p.days}</td><td>${esc(p.resources)}</td><td>${esc(p.after.join(', ') || '—')}</td></tr>`).join('')}</tbody></table></div></details>${c.change ? '<details open><summary>Status & Änderungen · Aufgabe 2</summary>' : ''}<p class="small">${c.change ? esc(c.reference_plan) : ''}</p><ul>${(c.change || []).map(x=>`<li>${esc(x)}</li>`).join('')}</ul>${c.change ? '</details>' : ''}<div class="note">${esc(c.deliverables)}</div></section>`; }
function legacyEditor(r) {
  return `<p class="small muted">Texte können Tabellenzeilen enthalten. Alle Zeiten als T1, T2 … angeben.</p><label for="plan">01 · Basisplan & Meilensteine</label><textarea id="plan" maxlength="50000" placeholder="Paket | Start | Ende | Verantwortlich\n…\nMeilensteine: …"></textarea><label for="risks">02 · Risiken & angepasster Plan</label><p class="small muted">${r.stage==='plan' ? 'Nach verbindlichem Abschluss des Basisplans werden Ausgangsplan und Änderungen freigegeben. Die Zeit läuft weiter.' : 'Ihr Basisplan ist gesperrt. Verwenden Sie für diese Aufgabe den bereitgestellten Ausgangsplan.'}</p><textarea id="risks" ${r.stage==='plan' ? 'disabled' : ''} maxlength="50000" placeholder="Risiko | Beleg | Priorität | Auswirkung | Maßnahme | Verantwortlich\n…\nAktualisierte Termine / Expressentscheidung / Eskalation: …"></textarea>`;
}
function choiceGroup(name, item, selected) {
  return `<fieldset class="choices"><legend>${esc(item.text)}</legend>
    ${item.options.map((option,i)=>`<label><input type="radio" name="${name}"
      value="${i}" ${selected===i ? 'checked' : ''}>${esc(option)}</label>`).join('')}
    </fieldset>`;
}
function quizEditor(r) {
  return `<p class="small">Block ${r.stage==='plan' ? '1 · Planung' : '2 · Änderungen'} ·
    <span id="progress"></span></p>
    <div id="questions"></div>
    <input type="hidden" id="plan"><input type="hidden" id="risks">`;
}
function mountQuestions(r) {
  const field = $(r.stage);
  const values = field.value ? JSON.parse(field.value) : [null,null,null];
  const update = () => {
    $('progress').textContent = values.filter(x=>x!==null).length + ' von 3 beantwortet';
  };
  $('questions').innerHTML = state.case.questions.map((q,i) =>
    choiceGroup('item'+i, q, values[i])).join('');
  update();
  $('questions').addEventListener('change', event => {
    values[Number(event.target.name.slice(4))] = Number(event.target.value);
    field.value = JSON.stringify(values);
    update();
    error('');
    field.dispatchEvent(new Event('input'));
  });
}
function work() {
  const r = active(), index = state.rounds.indexOf(r);
  nav(index+1);
  $('app').innerHTML = `<section class="work-head"><div><p class="eyebrow">Runde ${index+1} / 2 · ${r.condition === 'ai' ? 'KI-Assistenz' : 'Manuelle Bearbeitung'}</p><h1>${esc(state.case.title)}</h1><p class="small muted">Beide Aufgaben innerhalb einer Runde bearbeiten. Ihre Entscheidung zählt.</p></div><div class="timer"><span id="clock"></span><small>verbleibende Zeit</small></div></section><div class="workspace">${material(state.case)}<div><section class="card editor"><div class="toolbar"><h2>${isQuiz() ? 'Ihre Auswahl' : 'Ihr Arbeitsergebnis'}</h2><span class="badge">${r.condition === 'ai' ? 'MENSCH + KI' : 'MANUELL'}</span></div>${isQuiz() ? quizEditor(r) : legacyEditor(r)}<div class="actions"><button id="save">Jetzt speichern</button><button class="primary" id="submit">${r.stage==='plan' ? 'Ersten Block abschließen →' : 'Runde verbindlich abgeben →'}</button></div><p id="save-state" class="save-state" role="status">Auf dem Server gespeichert.</p></section>${r.condition==='ai' ? `<section class="card ai-panel"><p class="card-number">ASSISTENZ · ENTSCHEIDUNG BLEIBT BEI IHNEN</p><h2>Eine zweite Perspektive</h2><p class="small muted">Fallmaterialien und Ihr gespeicherter Entwurf werden mitgesendet. Vorschläge prüfen und selbst in Ihre Antwort übertragen.</p><label id="question-label" for="question">Ihre Frage an die KI</label><textarea id="question" maxlength="4000" placeholder="Prüfe meinen Plan auf Abhängigkeiten und Ressourcenkonflikte."></textarea><div class="actions"><button class="primary" id="ask">KI fragen</button><span class="small" id="ai-status" role="status"></span></div><div id="chat"></div></section>` : `<div class="note">Manuelle Bedingung: KI-Funktionen sind für diese Runde serverseitig gesperrt. Nutzen Sie ausschließlich die bereitgestellten Materialien.</div>`}</div></div>`;
  let draft = r.draft;
  const backup = sessionStorage.getItem(backupKey());
  if (backup) { try { draft = JSON.parse(backup); dirty=true; } catch { error('Lokale Sicherung beschädigt. Serverstand geladen.'); } }
  $('plan').value=draft.plan; $('risks').value=draft.risks; $('plan').disabled=r.stage==='risks';
  if (isQuiz()) {
    mountQuestions(r);
    if ($('question')) $('question').placeholder = 'Welche Randbedingungen sind bei dieser Auswahl wichtig?';
  }
  if (dirty) $('save-state').textContent='Lokaler Entwurf wiederhergestellt; bitte speichern.';
  for (const id of ['plan','risks']) $(id).addEventListener('input', () => {
    dirty=true; sessionStorage.setItem(backupKey(), JSON.stringify(readDraft()));
    $('save-state').textContent='Ungespeicherte Änderungen …';
    clearTimeout(saveTimer); saveTimer=setTimeout(()=>flush().catch(err=>error(err.message)),700);
  });
  bind('save', flush);
  bind('submit', async () => {
    const finishingPlan = active().stage === 'plan';
    if (isQuiz() && document.querySelectorAll('#questions input:checked').length !== 3)
      throw new Error('Bitte alle drei Fragen beantworten.');
    if (!await askBefore(finishingPlan ? 'Ersten Block endgültig sperren und Änderungen öffnen? Die Zeit läuft weiter.' : 'Runde endgültig abgeben? Danach können Sie die Antworten nicht mehr ändern.', finishingPlan ? 'Block abschließen' : 'Runde abgeben')) return;
    const key=backupKey(), requestContext=context(), requestToken=token, currentGeneration=generation; const payload=readDraft();
    document.querySelectorAll('#questions input').forEach(input=>input.disabled=true);
    $('submit').disabled=true; $('plan').disabled=true; $('risks').disabled=true;
    try { await flush(); const next=await api(finishingPlan ? 'plan' : 'submit',{...payload,_context:requestContext},requestToken); sessionStorage.removeItem(key); if(generation===currentGeneration){state=next;dirty=false;render();} }
    finally { if ($('submit') && generation===currentGeneration) { document.querySelectorAll('#questions input').forEach(input=>input.disabled=false); $('submit').disabled=false; $('plan').disabled=active()?.stage==='risks'; $('risks').disabled=active()?.stage==='plan'; } }
  });
  bind('ask', async () => {
    const question=$('question').value, currentGeneration=generation, requestContext=context(), requestToken=token, started=Date.now();
    $('ask').disabled=true; $('ai-status').textContent='Anfrage läuft (0 s) …';
    const waitTimer=setInterval(() => {
      if (generation===currentGeneration && $('ai-status')) $('ai-status').textContent=`Anfrage läuft (${Math.floor((Date.now()-started)/1000)} s) …`;
      else clearInterval(waitTimer);
    }, 1000);
    try { await flush(); await api('ai',{question,_context:requestContext},requestToken); if(generation===currentGeneration && $('question')) $('question').value=''; }
    catch(err) { if(generation===currentGeneration) error(err.message); }
    finally {
      clearInterval(waitTimer);
      if(generation===currentGeneration) {
        const next=await api('session',undefined,requestToken);
        if(generation===currentGeneration) { state=next; if (!active()) render(); else { renderChat(); if($('ai-status')) $('ai-status').textContent=''; } }
      }
    }
  });
  renderChat(); startClock();
}
function readDraft() { return {plan:$('plan').value, risks:$('risks').value}; }
function flush() {
  clearTimeout(saveTimer);
  if (!$('plan') || !active()) return saveChain;
  const payload=readDraft(), key=backupKey(), requestContext=context(), requestToken=token, currentGeneration=generation;
  const action=saveChain.catch(err=>error(err.message)).then(async()=>{
    await api('save',{...payload,_context:requestContext},requestToken);
    if (generation===currentGeneration && $('plan') && JSON.stringify(readDraft())===JSON.stringify(payload)) {
      dirty=false; sessionStorage.removeItem(key);
      $('save-state').textContent='Gespeichert · ' + new Date().toLocaleTimeString('de-DE');
    }
  });
  saveChain=action; return action;
}
function renderChat() {
  if (!$('chat')) return;
  const calls = active().ai_calls, left = Math.max(0, 12 - calls.length);
  if ($('question-label')) $('question-label').textContent = `Ihre Frage an die KI (${calls.length} / 12 genutzt)`;
  if ($('ask')) { $('ask').textContent = `KI fragen (${left} frei)`; $('ask').disabled = left === 0; }
  $('chat').innerHTML=calls.map(c=>`<div class="chat-entry"><strong>Ihre Frage</strong><p>${esc(c.question)}</p><strong>${c.status==='completed' ? 'KI-Vorschlag' : 'Status: '+esc(c.status)}</strong><pre>${esc(c.status==='completed' ? c.answer : c.error || 'Anfrage läuft oder wurde unterbrochen. Nach 90 Sekunden ist ein neuer Versuch möglich.')}</pre></div>`).join('');
}
function startClock() {
  deadline=Date.now() + state.remaining_seconds*1000;
  const update=()=>{
    const seconds=Math.max(0,Math.ceil((deadline-Date.now())/1000));
    if ($('clock')) $('clock').textContent=String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');
    if (seconds===0) { clearInterval(tick); load().catch(err=>error(err.message)); }
  };
  update(); tick=setInterval(update,500);
  const currentGeneration=generation, requestToken=token;
  let polling=false;
  poll=setInterval(async()=>{
    if (polling || generation!==currentGeneration) return;
    polling=true;
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),10000);
    try {
      const next=await api('clock',undefined,requestToken,controller.signal);
      if (generation!==currentGeneration || token!==requestToken) return;
      if (next.case_id!==active()?.case_id || next.stage!==active()?.stage) {
        const updated=await api('session',undefined,requestToken,controller.signal);
        if (generation!==currentGeneration || token!==requestToken) return;
        state=updated; dirty=false; render();
      } else {
        deadline=Date.now()+next.remaining_seconds*1000;
      }
    } catch(err) {
      if (generation===currentGeneration) error('Verbindung unterbrochen. Lokalen Entwurf behalten; erneut speichern. '+err.message);
    } finally { clearTimeout(timeout); polling=false; }
  },10000);
}
function between() {
  nav(2);
  const r=state.rounds[0];
  $('app').innerHTML=`<section class="hero"><div><p class="eyebrow">Runde 1 abgeschlossen</p><h1>Ein Moment<br>zum <em>Durchatmen.</em></h1><p class="lead">${r.status==='timed_out' ? 'Die Zeit ist abgelaufen. Der letzte rechtzeitig gespeicherte Stand wurde als unvollständiges Ergebnis gesichert.' : 'Ihr Ergebnis wurde verbindlich gespeichert.'}</p></div></section><section class="card"><h2>Kurze Pause</h2><p class="muted">Bitte die erste Aufgabe nicht weiterbearbeiten und Ergebnisse nicht besprechen. Starten Sie die nächste Runde nach der Pause gemeinsam mit der Studienleitung.</p><p>Als Nächstes: <strong>${state.rounds[1].condition==='ai' ? 'KI-Assistenz' : 'manuelle Bearbeitung'}</strong>. Neues Fallmaterial, erneut ${roundDuration()}.</p><div class="actions"><button class="primary" id="next">Zweite Runde starten →</button>${state.pilot ? '<button id="export">Bisherige Pilot-Ergebnisse herunterladen</button>' : ''}</div></section>`;
  bind('next',async()=>{state=await api('start',{}); dirty=false; render();});
  if (state.pilot) bindExport();
}
function surveyForm() {
  return Object.entries(state.survey).map(([key,[label,options]]) =>
    `<label for="${esc(key)}">${esc(label)}</label><select id="${esc(key)}">
      <option value="">Bitte auswählen</option>
      ${options.map(option=>`<option ${state.reflection[key]===option?'selected':''}>${esc(option)}</option>`).join('')}
    </select>`).join('');
}
function reflection() {
  nav(3);
  const keys = state.survey ? Object.keys(state.survey) : ['time_spent','trust','human_decisions','workload','protocol_deviations'];
  const exportBlock = state.pilot
    ? '<button id="export" class="full-width">Pilot-Aufzeichnung herunterladen ↓</button><p class="note">Pilot-Sitzung: Diese Ergebnisse werden standardmäßig aus der formalen Analyse ausgeschlossen. Auf geteilten Rechnern heruntergeladene Dateien danach löschen.</p>'
    : `<p class="note">Ihre Aufzeichnung ist unter der Kennung <strong>${esc(state.participant)}</strong> bei der Studienleitung gesichert. Auf geteilten Studienrechnern wird keine Datei lokal heruntergeladen, damit nachfolgende Personen keine Antworten einsehen können. Bitte klicken Sie abschließend auf „Sitzung verlassen“.</p>`;
  $('app').innerHTML=`<section class="hero"><div><p class="eyebrow">Beide Runden beendet</p><h1>Was hat sich<br><em>verändert?</em></h1><p class="lead">Ihre Beobachtungen helfen, die Ergebnisse einzuordnen. Eine schnelle Antwort ist nicht automatisch eine gute Antwort.</p></div></section><div class="grid-two"><section class="card"><h2>Ihre Reflexion</h2>${state.survey ? surveyForm() : [['time_spent','Wofür haben Sie die meiste Zeit gebraucht?'],['trust','Welche KI-Aussagen haben Sie geprüft oder verworfen?'],['human_decisions','Welche Entscheidungen müssen bei Menschen bleiben?'],['workload','Wie hat sich die Arbeitsbelastung zwischen den Runden verändert?'],['protocol_deviations','Gab es technische Probleme oder Abweichungen von den Regeln?']].map(([key,label])=>`<label for="${key}">${label}</label><textarea id="${key}" rows="2" maxlength="5000">${esc(state.reflection[key]||'')}</textarea>`).join('')}<div class="actions"><button id="reflect" class="primary">Reflexion speichern</button><span id="reflection-status" role="status" class="small"></span></div></section><section class="card"><div class="done-icon">✓</div><h2>Ergebnisse gesichert</h2><p class="muted small">${state.scores ? 'Jede richtige Antwort zählt einen Punkt. Offene Fragen zählen null Punkte.' : 'Zwei Personen bewerten die Freitexte unabhängig.'}</p><div class="results-grid">${state.rounds.map((r,i)=>`<div class="result"><strong>Runde ${i+1} · ${esc(r.case_id)}</strong><span>${r.status==='submitted' ? 'Abgegeben' : 'Zeitlimit · unvollständig'}<br>${Math.round(r.ended_at-r.started_at)} Sekunden${state.scores ? `<br>${r.condition==='ai'?'Mit KI':'Manuell'} · <b>${state.scores[i].points} / 6 Punkte</b><br>${state.scores[i].unanswered} offen` : ''}</span></div>`).join('')}</div>${exportBlock}<button id="leave">Sitzung verlassen</button></section></div>`;
  const saveReflection = async () => {
    clearTimeout(saveTimer);
    if (!$(keys[0])) return;
    const payload = {};
    for (const key of keys) payload[key] = $(key).value;
    const action = saveChain.catch(err=>error(err.message)).then(()=>api('reflect', payload));
    saveChain = action;
    await action;
    if (keys.some(key=>$(key)?.value !== payload[key])) return;
    state.reflection = payload;
    dirty = false;
    if ($('reflection-status')) {
      const open = keys.filter(key=>!payload[key]).length;
      $('reflection-status').textContent = state.survey && open
        ? `Zwischenstand gespeichert · ${open} offen` : 'Reflexion gespeichert.';
    }
  };
  for (const key of keys) $(key).addEventListener('input', () => {
    dirty = true;
    $('reflection-status').textContent = 'Ungespeicherte Änderungen …';
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => saveReflection().catch(err => error(err.message)), 700);
  });
  bind('reflect', saveReflection);
  bind('leave', async () => {
    if (dirty) await saveReflection();
    clearSessionStorage();
    token=''; state=null; history.replaceState(null,'','/'); render();
  });
  if (state.pilot) bindExport(() => dirty ? saveReflection() : null);
}
function clearSessionStorage() {
  sessionStorage.removeItem('pm-token');
  for (const k of Object.keys(sessionStorage)) if (k.startsWith('pm-draft-')) sessionStorage.removeItem(k);
}
function bindExport(before) {
  bind('export', async () => {
    if (!await askBefore('Hinweis für geteilte Rechner: Die JSON-Datei bleibt im Download-Ordner für andere sichtbar. Pilot-Aufzeichnung trotzdem herunterladen?', 'Herunterladen')) return;
    if (before) await before();
    download('pm-lab-' + state.participant + '.json', await api('export'));
  });
}
function render() {
  $('lab-confirm')?.close();
  generation++;
  window.scrollTo(0,0);
  clearInterval(tick); clearInterval(poll); clearTimeout(saveTimer);
  $('session-label').textContent=state?.participant || 'Studienvorbereitung';
  $('phase-badge').textContent=state && !state.pilot ? 'STUDIE' : 'PILOT';
  if (!state || state.rounds[0].status==='ready') intro();
  else if (active()) work();
  else if (state.rounds[1].status==='ready') between();
  else reflection();
}
async function load() { if(token) state=await api('session'); render(); }
window.addEventListener('beforeunload',event=>{ if(dirty){event.preventDefault();event.returnValue='';} });
(async()=>{try{health=await api('health'); if(token) sessionStorage.setItem('pm-token',token); await load();}catch(err){error(err.message); $('app').innerHTML='<section class="card"><h2>Sitzung nicht erreichbar</h2><p>Server starten oder den Einladungslink prüfen. Ein neuer Pilot verändert keine vorhandenen Ergebnisse.</p><button id="reset">Neuen Pilot öffnen</button></section>';bind('reset',()=>{token='';state=null;clearSessionStorage();history.replaceState(null,'','/');intro();});}})();
