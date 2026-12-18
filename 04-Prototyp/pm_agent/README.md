# PM-Agent

Website der Projektgruppe 4 zum Thema „KI im Projektmanagement“. Kern ist ein KI-Agent für die
Planungsphase von Softwareprojekten: Aufgaben zerlegen, Aufwand schätzen, nach Skills und
Verfügbarkeit zuweisen, Terminplan und Risiken ableiten. Die Projektleitung prüft und
entscheidet.

Die Website begleitet das Projekt vom Auftrag bis zum nächsten Durchlauf.
Die Agenten nutzen die OpenAI Responses API. Das eingebettete [KI-Lab](../ki_lab/README.md)
vergleicht zwei Planungsfälle mit und ohne KI-Hilfe.

## Kurssimulation unter Windows

Für das KI-Lab den ganzen Ordner `04-Prototyp` kopieren. Neben `pm_agent` muss
`ki_lab` mit `server.py` und den zugehörigen Dateien liegen.

1. In einer separaten lokalen Projektkopie mit eingerichtetem `uv` die Datei
   `Start-Kurs.cmd` doppelt anklicken. Sie erstellt `logs/Historie.html` aus lokalen
   Planungs- und Kontrollläufen und startet die Website auf `http://localhost:8518`.
   Auch ohne `.env` startet die Oberfläche. Gespeicherte Pläne und die Startseite des
   KI-Labs lassen sich ohne Modellzugang zeigen. Für KI-Antworten ist ein Zugang nötig.
   Bei einem Netzausfall die bereits erzeugte HTML-Datei direkt öffnen.
2. Für die Wiedergabe den Wert von `adopted` aus `data/projekt.json` ohne Anführungszeichen
   in `data/kurs-start.txt` hinterlegen und die Seite neu laden. Nur der passende Plan
   ohne Fortschritt, Testergebnisse oder spätere Entscheidungen startet am Projektbeginn.
   Ohne passende Markierung rechnet die Website mit dem aktuellen Datum.
3. In der Seitenleiste **„Mit heutigem Datum rechnen“** einschalten, um die Prognose
   zu vergleichen. Bei einem Wechsel des Stichtags werden frühere Agentenvorschläge
   für Status und Kontrolle aus der Ansicht entfernt. Die Protokolle bleiben erhalten.

Zum Projektstart zeigt „Abschluss“ die ausstehenden Entscheidungen als Vorschau.
Die Archivierung bleibt gesperrt, solange schwere Fehler offen sind oder eine
Muss-Anforderung weder abgenommen noch begründet zurückgestellt wurde.
Gespeicherter Fortschritt beendet die Wiedergabe. Projektdateien und Protokolle
bleiben lokal. [Ablauf für die Vorführung](docs/kurs.md)

## Oberfläche

```bash
cd 04-Prototyp/pm_agent
uv run --env-file .env streamlit run app.py
```

Streamlit lädt die lokale Bindung aus `.streamlit/config.toml` neben `app.py`. Die
Oberfläche ist damit unter `http://localhost:8501` erreichbar, auch wenn `streamlit run`
die Skriptdatei aus einem anderen Verzeichnis aufruft. Der obige Befehl verwendet den
Projektordner für `uv` und die relative Datei `.env`.

Über dem Menü wählt „Ansicht“ zwischen Leitung und Team. Eine Anmeldung gibt es nicht: Die
Ansicht ordnet die Seiten, sie schützt keine Daten. In der Ansicht Leitung hat das Menü acht
Einträge. Vorbereiten, Kontrolle und Info fassen mehrere Seiten zusammen: Sie stehen als Reiter
oben auf der Seite (`ui.GROUPS`), wobei der Eintrag der Gruppe im Menü hervorgehoben bleibt.
Team, Stunden und Fortschritt sieht die Leitung nur: Jedes Teammitglied trägt sie selbst ein.
In der Ansicht Team wählt man unter „Ich bin“ seinen Namen (oder „Neu im Team …“); das Menü
zeigt dann Mein Bereich, Projektstand, KI-Lab und Info. Die Seiten:

| Seite | Inhalt |
|---|---|
| Startseite | Überblick, Stand des übernommenen Projekts in Kacheln (Aufgaben, Fortschritt, im Verzug, voraussichtliches Ende) und „Als Nächstes“ mit Grund, ohne Ergebniszeile |
| Vorbereiten · Projektauftrag | Idee und Termine eintragen; der Agent entwirft Ziel, Nutzen, Umfang, Beteiligte (als Rollen), Erfolgskriterien und Rahmenbedingungen; Python prüft; die Projektleitung ändert und gibt frei; als Markdown herunterladen |
| Vorbereiten · Anforderungen | Der Agent entwirft User Stories mit Priorität (Muss, Soll, Kann) und Akzeptanzkriterien aus dem Projektauftrag; Python prüft, dass jedes Erfolgskriterium eine Anforderung hat; Bearbeiten in einer Tabelle, Freigabe, Markdown |
| Vorbereiten · Entwurf | Der Agent entwirft Bausteine (Rollen, Komponenten, Fremdsysteme), Schnittstellen mit typisierten Feldern und Fehlercodes und die Abläufe zwischen ihnen; Python prüft jeden Schritt gegen seine Schnittstelle und dass jede Muss-Anforderung einen Ablauf hat, und zeichnet daraus die Sequenzdiagramme; vier Tabellen, Freigabe, Markdown mit Mermaid-Diagrammen |
| Vorbereiten · Testplan | Der Agent entwirft Testfälle aus den Akzeptanzkriterien (feste IDs R1.1 …) und den Schnittstellen; Python prüft, dass jedes Kriterium einer Muss-Anforderung einen Testfall hat, und meldet Schnittstellen und Fehlercodes ohne Test; Freigabe, Markdown |
| Umsetzen · Planung | Das Team, wie seine Mitglieder es eingetragen haben (nur lesend); Plan mit dem Agenten erstellen, prüfen, anpassen, exportieren, als Projekt übernehmen; je Projektwoche eine Demo, die Python gegen den Zeitplan prüft; optionaler Effizienzvergleich (mit vs. ohne Agent) |
| Umsetzen · Durchführung | Wer in den nächsten fünf Arbeitstagen womit beginnt (aus der Prognose); Status, Fertigdatum, Ist-Stunden und geschätzter Rest je Aufgabe, wie das Team sie eingetragen hat, mit dem voraussichtlichen Ende je Aufgabe; der Agent schlägt Zusammenfassung und nächste Schritte vor; optionaler Effizienzvergleich; Statusbericht und Arbeitspaketbeschreibungen aus Vorlagen (`src/pm_agent/templates`) |
| Umsetzen · Kontrolle · Test | Ergebnisse je Testfall eintragen; jeder fehlgeschlagene Fall braucht einen offenen Fehler (Schwere, Ursache, Aufgabe); ein Fehler öffnet seine Aufgabe auf Knopfdruck wieder, hält beim Beheben den Tag (`fixed_on`) fest und lässt sich wieder öffnen oder über „Eintrag“ ändern |
| Umsetzen · Kontrolle | Sechs Reiter: Stand, Prognose, Plan und Ist, Kennzahlen, Demos, Agent und Bericht; beim Ankommen ist der Reiter gewählt, der die Ergebniszeile erklärt (Prognose, wenn das Ende das Problem ist, sonst Stand). Aufgaben im Verzug stehen einmal in einer Tabelle mit den Aufgaben, die auf sie warten. Wochen-Demos mit Rückblick (gezeigt?, was ging schief, Ursache, Maßnahme; Maßnahmen zum Abhaken, ein Haken lässt sich wieder entfernen); Plan/Ist-Vergleich, Verzug, Prognose des Endes (restliche Arbeit ab dem Stichtag, mit den Aufgaben, die auf verspätete warten) und von dort der Weg zurück in die Planung: „Rest mit dem Agenten umplanen“ lädt die unfertigen Aufgaben als Plan ab dem Stichtag; Earned Value nach der 0/100-Methode (Planwert, Fertigstellungswert, Ist-Stunden, SPI, CPI); Kosten bei gesetztem Stundensatz; der Agent bewertet den Stand und schlägt Gegenmaßnahmen vor, und wo eine Maßnahme Aufgaben umverteilt, rechnet Python ihre Wirkung auf die Prognose nach; optionaler Effizienzvergleich; Zeit und Token aller Agentenläufe sowie phasenübergreifende Übersicht und CSV-Export des Effizienzvergleichs (`logs/agent_vergleich.csv`); alles zusammen als Kontrollbericht aus einer Vorlage |
| Umsetzen · Abschluss | Abnahme je Anforderung (Python schlägt aus Tests und Fehlern vor, die Projektleitung entscheidet; zurückgestellt nur mit Grund); Lessons Learned vom Agenten mit Bezug auf Fehler und Wochen; optionaler Effizienzvergleich; Abschlussbericht mit tatsächlichem Ende und den Aufgaben, die später fertig wurden als geplant. Reiter „Betrieb“ (optional): Betriebshandbuch je Baustein (Verantwortliche als Rolle, Bereitstellung, Überwachung, Rücknahme) und Störungen (lassen sich als behoben markieren, wieder öffnen und über „Eintrag“ ändern). Reiter „Nächster Durchlauf“: nächster Backlog mit Herkunft; ein neuer Durchlauf legt die Dateien unter `data/archiv/<Datum>` ab und beginnt ein Vorhaben mit dem Backlog |
| Team · Mein Bereich | Eigene Fähigkeiten mit Stufe, Stunden pro Woche, Abwesenheit und Notiz; wer neu ist, trägt sich hier ins Team ein. Darunter die eigenen Aufgaben des übernommenen Plans: Status, Fertigdatum, Ist-Stunden, Rest und Notiz eintragen und speichern. Ein Link ins KI-Lab |
| Team · Projektstand | Wo das ganze Projekt steht, für jedes Mitglied: Kacheln (Aufgaben, Fortschritt, im Verzug, voraussichtliches Ende), die geplanten Stunden je Person nach fertig, in Arbeit und offen, und Plan und Prognose je Aufgabe wie in der Kontrolle; nichts zu ändern |
| KI-Lab | Zwei Runden mit je zwei Blöcken à drei Auswahlfragen und maximal acht Minuten pro Runde. Nach jedem Block die Abgabe direkt im eingebetteten Lab bestätigen. Nach beiden Runden folgen sechs Feedbackfragen. Der Studienserver startet aus `../ki_lab`. |
| Info · Über uns, Impressum | Projektkontext; Impressumsangaben trägt das Team noch ein |

**Diagramme lesen.** Im Entwurf verteilt Python lange Schnittstellennamen und Nachrichten
auf mehrere Zeilen. Auf schmalen Bildschirmen lässt sich das Sequenzdiagramm seitlich
verschieben. Unter **Kontrolle → Plan und Ist** stehen die Aufgabennamen neben den
Balken. Beim Überfahren erscheinen auch Person und Status. Unter **Kennzahlen** zeigt
der größere grüne Punkt den Fertigstellungswert und der kleinere ockerfarbene Punkt
die Ist-Stunden. So bleiben beide sichtbar, wenn die Werte übereinstimmen.

Über jeder Seite einer Phase steht der Projektpfad mit allen neun Schritten (Projektauftrag →
Anforderungen → Entwurf → Testplan → Planung → Durchführung → Test → Kontrolle → Abschluss):
Was erledigt ist, trägt ein Häkchen, die aktuelle Seite ist umrandet. Eine
Phase vor dem Plan, die nicht freigegeben ist (ein Entwurf, seit der Freigabe geändert, oder
übersprungen, obwohl schon ein Projekt läuft), ist gestrichelt und sagt „nicht freigegeben“.
Übersprungen werden darf sie: Die Planung arbeitet dann wie ohne Anforderungen bzw. ohne Entwurf. Mit einem übernommenen Projekt folgt eine
Zeile „Jetzt dran“ mit einem Knopf zur passenden Seite; auf dieser Seite selbst entfällt sie,
und neben der Prognose (Durchführung) nennt sie nur, was zu tun ist. Jeder Abschnitt nennt, wer dort
handelt: AGENT schlägt vor, PYTHON rechnet und prüft, DU trägst ein und entscheidest.

Darunter steht das Ergebnis der Seite in einer Zeile: rot mit „Achtung“, wenn etwas schiefgeht
(Deadline verpasst, Fehler in der Prüfung), golden mit „Zu entscheiden“, grün mit „In Ordnung“
(`ui.verdict`). Die Einzelheiten folgen darunter, jede Tatsache einmal: Unter einer Tabelle
steht nur, was keine Zeile zeigt, je Art in einer Zeile. Prioritäten sind in jeder Tabelle
farbig: Muss rot, Soll gelb, Kann grün (`ui.style_priority`, im Editor ein farbiger Punkt).

Durchführung und Kontrolle rechnen mit dem übernommenen Plan (`data/projekt.json`) und dem
erfassten Fortschritt. Ein Logo erscheint oben rechts, sobald `assets/logo.svg` oder
`assets/logo.png` existiert.

Farben und Schrift stehen in `.streamlit/config.toml`. Hervorhebung, Karten, Schaltflächen und
Übergänge (Seitenwechsel, Reiter, Gespräch mit dem Agenten, Hover, Drücken) stehen in
`assets/style.css`; `app.py` lädt die Datei bei jedem Lauf. Alle Übergänge nutzen eine Kurve
und wenige Dauern (`--press` bis `--page` in `:root`): je häufiger etwas passiert, desto
kürzer. Nur die Startseite nimmt sich beim Öffnen Zeit (eigene Größen von `--show` bis
`--sway`, eine Quellregel hält sie dort): Überschrift, Antwort und Diagramm erscheinen
nacheinander aus einer leichten Unschärfe, hinter der Überschrift wandert ein Licht, die drei
Schritte schweben, die Zahlen des Projekts zählen hoch, und weiter unten erscheinen die
Kacheln beim Scrollen und neigen sich zum Zeiger. Browser ohne scrollgebundene Animationen
(Firefox) zeigen die Kacheln sofort. Wer im System weniger Bewegung eingestellt hat, sieht
nichts mehr wandern, sich heben, neigen oder nachgeben, auch nicht beim Auf- und Zuklappen;
Neues blendet nur kurz ein, Licht und Diagramm der Startseite stehen still, die Figur eines
Agentenlaufs läuft nicht, und die Zahlen stehen sofort da.

Für KI-Runden im KI-Lab zusätzlich `OPENAI_API_KEY` und `PM_MODEL` in `.env` eintragen. Ohne
sie funktionieren die Runden ohne KI, KI-Runden melden einen Fehler.

### Seite Planung

Sechs Schritte als Reiter:

1. **Team**: zeigt das Team aus `data/team.json` nur lesend — Personen mit Skills (z. B.
   `Python 4, SQL 3`), Wochenstunden und Abwesenheiten (z. B. `01.12.2026–05.12.2026, 23.12.2026`:
   an diesen Tagen wird für die Person keine Arbeit eingeplant). Jedes Teammitglied pflegt seine
   Angaben selbst in der Ansicht Team unter „Mein Bereich“. Ohne Zustimmung des Teams startet
   keine Planung.
2. **Projekt**: Idee, Start, Deadline und, wenn es welche gibt, freie Tage für alle
   (Feiertage, eine Pause), an denen niemand eingeplant wird.
3. **Planung**: Der Agent plant, jede Runde erscheint sofort. Alternativ einen protokollierten Lauf
   aus `logs/` öffnen, ohne den Agenten erneut aufzurufen (z. B. für Vorführungen).
4. **Ergebnis**: Planende, Fehler, Warnungen, Gantt-Diagramm, Auslastung, Begründungen, Risiken.
   „Aufgabe im Detail“ erklärt eine Aufgabe: warum diese Person, welche Skills sie dafür hat,
   was vorher fertig sein muss und was darauf wartet, wie viele Arbeitstage Puffer sie hat
   und wer im Team sie sonst übernehmen könnte.
5. **Anpassen**: zwei Wege. Mit dem Agenten: einen Wunsch oder eine Annahme eintippen oder einen
   der Vorschläge anklicken, die Python aus der Prüfung ableitet („Clara
   übernimmt die Tests“, „Was, wenn das Backend doppelt so lange dauert?“); der Agent ändert
   den Plan, Python prüft ihn und zeigt die Unterschiede zum bisherigen Plan, erst
   „Übernehmen“ macht ihn gültig. Von Hand: Tabelle ändern und erneut prüfen, ohne LLM.
6. **Übernehmen**: Plan als Projekt übernehmen oder als Markdown, CSV oder Excel-Datei herunterladen.
   In Excel stehen Aufgabe, Person, Aufwand und Termine auf „Projektplan“. Auf „Details“
   findest du über dieselbe ID Abhängigkeiten, Skills, Anforderungen und Begründungen.
   Beide Blätter haben Filter und eine fixierte Kopfzeile. Das CSV-Format bleibt unverändert.
   Jeder Export wird mit Dauer und Änderungen in `logs/runs.csv`
   vermerkt, als Datengrundlage für den Vorher-nachher-Vergleich. Die Datei wird nur
   fortgeschrieben, nie umgeschrieben: Passt sie nicht mehr (andere Spalten, von Hand oder
   in einem Tabellenprogramm verändert), wird sie unter `logs/runs-bis-<Zeit>.csv`
   beiseitegelegt, und eine neue beginnt. Ein Plan ohne Fehler lässt sich hier als Projekt
   übernehmen. Hat das bisher übernommene Projekt schon Fortschritt, wählt die Projektleitung:
   verwerfen, oder als frühere Arbeit behalten. Behalten passt zum Rest des Projekts, den die
   Seite Kontrolle mit „Rest mit dem Agenten umplanen“ lädt: Fertige Aufgaben und die gebuchten
   Stunden begonnener Aufgaben bleiben in allen Kennzahlen und Berichten; eine begonnene
   Aufgabe geht im neuen Plan „in Arbeit“ weiter, ihr gebuchter Teil zählt als fertig, sobald
   sie fertig ist. Steht eine fertige Aufgabe wieder im Plan, lehnt das Übernehmen ab: Sie
   würde doppelt zählen.

## Agenten

Alle Agenten laufen in derselben Schleife (`run_agent` in `src/pm_agent/agent.py`): Der Agent
entwirft ein Ergebnis, ein Werkzeug prüft es deterministisch, der Agent korrigiert, bis das
Einreichen-Werkzeug es annimmt. Liegt nach 10 Runden kein gültiges Ergebnis vor, hört der Agent
ohne Ergebnis auf oder wird eine Antwort abgeschnitten oder abgelehnt, bricht der Agent mit
einer `AgentError` ab. Nach 10 Runden nennt die Meldung den letzten Grund, aus dem ein Werkzeug
die Eingabe abgelehnt hat. Jeder Lauf wird in `logs/` protokolliert. Während ein Agent
arbeitet, läuft über seinem Statuskasten eine Figur je Runde ein Feld weiter (`ui.Track`, bis
zu 10 Felder und eine Fahne). Eine Runde, in der Python etwas abgelehnt oder beanstandet hat,
hinterlässt einen goldenen Punkt, die anderen einen grünen. Ist das Ergebnis angenommen,
steht die Figur an der Fahne: Dann entscheidet die Projektleitung.

| Agent | Aufruf | Werkzeuge | Die Prüfung verlangt |
|---|---|---|---|
| Planung | `run_planning(project, team)`; für Änderungen `run_replanning(project, team, plan, wish)`, gibt Plan und die Abwesenheiten aus dem Wunsch zurück | `check_plan`, `submit_plan`; beim Ändern auch `set_absence` (nur Personen aus dem Team, im Projektzeitraum; die Projektleitung übernimmt sie mit dem Plan ins Team) | einen Plan ohne Fehler; Warnungen (Überlastung, Deadline, kein Puffer, fehlende Skills) bleiben für die Projektleitung stehen |
| Durchführung | `run_status_summary(tracking, today)` in `followup.py` | `submit_status` | einen nächsten Schritt für jede Aufgabe im Verzug, keinen für fertige Aufgaben; liegt die Prognose nach der Deadline, das genaue Enddatum in der Zusammenfassung |
| Kontrolle | `run_control_report(tracking, today)` in `followup.py` | `submit_control` | eine Gegenmaßnahme für jede Aufgabe im Verzug; bei Verzug oder einer Prognose nach der Deadline nicht die Bewertung „im Plan“ |
| Projektauftrag | `run_charter(project)` in `lifecycle.py` | `submit_auftrag` | eindeutige IDs der Erfolgskriterien |
| Anforderungen | `run_requirements(project, charter)` in `lifecycle.py` | `submit_anforderungen` | jedes Erfolgskriterium abgedeckt, nur bekannte genannt, eindeutige IDs, mindestens eine Muss-Anforderung |
| Entwurf | `run_design(project, charter, requirements)` in `lifecycle.py` | `submit_entwurf` | bekannte Bausteine und Schnittstellen, jeder Schritt passt zum Vertrag, jede Schnittstelle in einem Ablauf, jede Muss-Anforderung mit Ablauf, eindeutige IDs |
| Testplan | `run_cases(project, requirements, design)` in `lifecycle.py` | `submit_testplan` | jedes Akzeptanzkriterium einer Muss-Anforderung hat einen Testfall, nur bekannte Kriterien, Schnittstellen und Fehlercodes genannt, eindeutige IDs |
| Lessons Learned | `run_lessons(tracking, today)` in `closing.py` | `submit_lessons` | jeder schwere Fehler und jede ausgefallene Demo kommt in mindestens einer Lehre vor, nur bekannte Bezüge genannt |

Sind Anforderungen freigegeben, ordnet der Planungs-Agent jede Aufgabe ihnen zu
(`requirement_ids`). `check_plan` meldet dann eine unbekannte Anforderung als Fehler und eine
Anforderung ohne Aufgabe oder Aufgaben ohne Anforderung als Warnung. Wie das ganze
Vorgehen von der Idee bis zur nächsten Iteration gedacht ist, beschreibt
[docs/lebenszyklus.md](docs/lebenszyklus.md). Ist ein Entwurf freigegeben, bekommt der
Planungs-Agent dessen Bausteine und Schnittstellen als Grundlage; geprüft wird dagegen nicht.
Die Sequenzdiagramme zeichnet `src/pm_agent/diagram.py`, nie der Agent.

Die Agenten für Durchführung und Kontrolle bekommen die fertig berechneten Kennzahlen und
rechnen nicht selbst. Sie sind ein Gerüst: Weitere Werkzeuge (zum Beispiel eine
Umplanung zum Durchrechnen) kommen in `followup.py` neben das Einreichen-Werkzeug. 

Zugang: `.env.example` nach `.env` kopieren, `OPENAI_API_KEY` und das Modell in
`PM_AGENT_MODEL` eintragen (kein Standard; ohne den Wert gilt `PM_MODEL` des KI-Labs). Bei einem
OpenAI-kompatiblen Endpunkt wie KI:connect der HSBI muss zusätzlich `OPENAI_BASE_URL` gesetzt sein
(sonst gehen Anfragen an `api.openai.com` und scheitern mit 401); das Reasoning (Standard
`medium`) steht in `PM_AGENT_REASONING_EFFORT`.

## Zuverlässigkeit und Laufzeit

[Messwerte, Grenzen und Prüfschritte](docs/leistung.md)

- Pro Seitenaufruf werden Terminplan, Bewertung und Prognose gemeinsam genutzt.
  Bei neuen Eingaben oder einem neuen Stichtag rechnen die Seiten erneut.
  Diagramme in Planung und Kontrolle entstehen beim Öffnen des jeweiligen Reiters.
- „Lauf abbrechen“ beendet die lokale Verarbeitung. Eine gesendete Modellanfrage
  kann noch abgerechnet werden. Bis sie endet, bleibt eine identische Anfrage
  im selben Serverprozess gesperrt. Optional begrenzt `PM_AGENT_RUN_TIMEOUT`
  die Wartezeit über alle Runden in Sekunden. Ohne diesen Eintrag gelten weiterhin
  die bisherigen Anfragegrenzen. Ein Zeitablauf storniert keine Anfrage beim Anbieter.
- Beim Speichern von Projekt, Vorhaben und Team ersetzt eine vollständige Datei
  das Original. Die zuvor lesbare JSON-Datei liegt daneben als `.json.bak`.
  Unlesbare Originale werden bei bestätigtem Ersatz separat als `.damaged.*` erhalten.
  Für die Wiederherstellung alle lokalen Instanzen schließen, den Ordner sichern,
  die Sicherung in einer separaten Kopie unter dem ursprünglichen Namen prüfen und
  nur den passenden Stand übernehmen. Auch Sicherungen enthalten personenbezogene
  Daten. Die Sperrdateien `.lock` dürfen liegen bleiben.
- Die Sperren gelten für kooperierende Prozesse auf einem lokalen Dateisystem.
  Änderungen an mehreren Dateien sind keine gemeinsame Datenbanktransaktion.

## Entwicklung

Voraussetzung: [uv](https://docs.astral.sh/uv/).

```bash
cd 04-Prototyp/pm_agent
uv sync
uv run ruff check .
uv run pytest
```

Der Test gegen die echte API kostet Geld und dauert einige Minuten. Ohne `OPENAI_API_KEY`
wird er übersprungen. Mit dem Key aus `.env`:

```bash
uv run --env-file .env pytest tests/test_agent_live.py
```

Ein Smoke-Test öffnet jede Seite in echten Browsern (bei 1440 px und 375 px, ohne Agentenlauf,
auf einem leeren Temp-Ordner, nie auf `data/`). Er läuft in der CI mit Chromium, Firefox und
WebKit und überspringt sich ohne `PM_BROWSERS`. Lokal mit installiertem Chrome:

```bash
uv sync --group browser
PM_BROWSERS=chrome uv run --group browser pytest tests/test_browsers.py
```

## Datenschutz

Das Repository ist öffentlich. Teamdaten (`data/`, auch Projektauftrag, Anforderungen und Entwurf in
`data/vorhaben.json`), Protokolle (`logs/`) und `.env` bleiben lokal und sind per `.gitignore`
ausgeschlossen. Für Projektauftrag, Anforderungen und Entwurf gehen nur Idee, Termine und die
Texte von Auftrag und Anforderungen an die API, keine Angaben zum Team; Beteiligte stehen dort als Rollen.

Der Agent schickt Projektidee und Teamdaten (Namen, Skills, Wochenstunden, Abwesenheiten,
Notizen) an den KI-Dienst in `OPENAI_BASE_URL` (in diesem Projekt der Endpunkt der Hochschule;
ohne die Variable die OpenAI API). Teammitglieder müssen vorher zustimmen; die Zustimmung nennt
den Dienst (`ui.ai_service`).

Das KI-Lab speichert Sitzungen in `../ki_lab/data/` (ebenfalls ausgeschlossen) und schickt in
KI-Runden Fallmaterial, Entwurf und Frage an denselben Dienst; die Einwilligung im Lab nennt ihn.
