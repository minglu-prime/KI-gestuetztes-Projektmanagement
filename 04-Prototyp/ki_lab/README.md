# KI-Lab

Lokaler Studienserver für den kontrollierten Vergleich: zwei Planungsfälle, einer ohne und einer
mit KI-Hilfe. Pro Runde gibt es acht Minuten für sechs Auswahlfragen. Nach beiden Runden
folgen insgesamt sechs Feedbackfragen. Der Code stammt aus Pull Request 12
(`feat/pm-experiment-lab`) und braucht nur die Python-Standardbibliothek (Python 3.11+).

## Vorzeitig abgeben

1. Alle drei Fragen im ersten Block beantworten. „Ersten Block abschließen“ wählen
   und mit „Block abschließen“ bestätigen. Danach sind die ersten Antworten gesperrt.
2. Die drei Fragen zu den Änderungen beantworten. „Runde verbindlich abgeben“ wählen
   und mit „Runde abgeben“ bestätigen. Die Restzeit muss nicht ablaufen.
3. Nach Runde eins „Zweite Runde starten“ wählen. Nach Runde zwei folgt die Reflexion.

Die Bestätigung erscheint direkt im Lab, auch wenn es in Streamlit eingebettet ist.
„Abbrechen“ lässt die Antworten zum Bearbeiten offen. Die Uhr läuft dabei weiter.

## Gleichzeitige Zugriffe

Der lokale Server stellt bis zu 64 Verbindungen in die Warteschlange und begrenzt
gleichzeitig bearbeitete Anfragen. Das ist keine Zusage für 64 Teilnehmende.
Die Uhr fragt alle zehn Sekunden nur Fall, Abschnitt und Restzeit ab.
Bei einem Wechsel lädt der Browser den vollständigen Stand neu. Maßgeblich
bleibt die Frist auf dem Server. Nur JavaScript und CSS verwenden ETags.
Sitzungsdaten und Antworten werden nicht im HTTP-Cache abgelegt.

## Kurztest

Je Block drei Fragen mit je einer richtigen Antwort aus vier Optionen. Nach dem Sperren des ersten Blocks erscheinen die Änderungen. Beide Blöcke teilen ein Zeitlimit. Die Punktzahlen erscheinen nach Runde zwei. Für neue private Fälle die Struktur von cases.json inklusive questions, survey und Übung übernehmen. correct ist der nullbasierte Index der richtigen Option. Lösungen bleiben serverseitig. Private Materialien vor der Freigabe prüfen.

Mit `python manage.py analyze --out private/report.json` die automatischen Ergebnisse unter `quiz` lesen. Der Export enthält `private/quiz.json`. Die alten Bewertungsdateien R1 und R2 gelten nur für Freitextfälle. Frühere Sitzungen behalten ihr gespeichertes Format. Für die formale Kurzstudie eine eigene Datenbank verwenden und die Konfiguration nach dem Pilot neu einfrieren.

## Starten

Über die Website: Seite **KI-Lab** in `../pm_agent` öffnen und „KI-Lab starten“ wählen.

Einzeln:

```bash
cd 04-Prototyp/ki_lab
python server.py
```

Dann `http://127.0.0.1:8874` öffnen. Der Server ist nur auf dem eigenen Rechner erreichbar.

- `--port`, `--db`: Port und Datenbankdatei.
- `--allow-frame http://localhost:8501`: diese lokale Seite darf das Lab einbetten. Ohne die
  Option ist Einbetten verboten. Erlaubt sind nur `http://localhost:<Port>` und
  `http://127.0.0.1:<Port>`.

Für KI-Runden `OPENAI_API_KEY` und `PM_MODEL` setzen (ersatzweise gilt `PM_AGENT_MODEL`). Ein
anderer OpenAI-kompatibler Dienst steht in `OPENAI_BASE_URL`, das Reasoning (Standard `medium`) in
`PM_LAB_REASONING_EFFORT`. Ohne Schlüssel und Modell funktionieren die Runden ohne KI;
KI-Runden melden einen protokollierten Fehler, es gibt keine Demo-Antworten. Der Freeze für die
formale Studie verlangt Key und Modell und hält den Modellnamen fest; ein datierter Snapshot ist
nicht nötig (Studienregel vom 21.11.2026, `01-Projektplanung/entscheidungen.md`). Jeder Aufruf
speichert das Modell, das geantwortet hat; die Auswertung nennt sie (`models_returned`).

Die formalen Fälle (Issue #6) gehören nicht ins öffentliche Repository. Das Lab liest sie aus
einer privaten Datei im selben Format wie `cases.json` (Fälle A und B, Übung, Version):
`PM_LAB_MATERIALS=private/formal.json` oder `--materials` bei `server.py` und `manage.py`. Ohne
Angabe gelten die öffentlichen Demofälle. `private/` ist per `.gitignore` ausgeschlossen. Fehlt die
Datei oder fehlt ihr ein Feld, startet das Lab nicht und nennt den Grund. Der Freeze hält Version,
Prüfsumme und Quelle (`öffentlich`/`privat`) fest, nicht den Pfad.

Studienleitung (Einladungen, Export, Auswertung, Löschung): `python manage.py --help`.

- Freitext-Altdaten – Auswertung mit getrennten Bewertungsdateien: `python manage.py analyze --ratings R1/ratings.json R2/ratings.json --out private/report.json` (`--ratings` ist auch mehrfach nutzbar). Fehlt eine zweite Bewertung, meldet die Auswertung dies ausdrücklich (`single_rater_ratings`, `warnings`).
- Freitext-Altdaten – Raterkalibrierung auf Pilot-Sitzungen: `python manage.py analyze --include-pilots --ratings R1/ratings.json R2/ratings.json --out private/pilot-report.json` (ohne `--include-pilots` bleiben Piloten ausgeschlossen).
- Löschung auf Anfrage nach Teilnehmerkennung: `python manage.py delete P001 --confirm`.

## Tests

```bash
python -m unittest discover -s tests -v
```

Was darüber hinaus im Browser geprüft ist und was vor dem Formalstart noch fehlt, steht in
[VERIFIKATION.md](VERIFIKATION.md).

## Daten

Sitzungen und Antworten liegen in `data/lab.db`, Exporte in `private/`. Beides ist per
`.gitignore` ausgeschlossen und gehört nicht ins öffentliche Repository.
