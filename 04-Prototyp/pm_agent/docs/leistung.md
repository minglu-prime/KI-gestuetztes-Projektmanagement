# Laufzeit und Zuverlässigkeit · 08.12.2026

Vergleich von `892f14a` und dem lokalen Arbeitsstand auf `codex/performance`.
Windows, Python 3.11, dasselbe Gerät und dieselbe Kurskopie mit 24 Aufgaben.
Beide Programmstände liefen nacheinander in getrennten Prozessen. Die Messwerte
sind Stichproben, keine zugesicherten Antwortzeiten.

## Seiten

Streamlit AppTest, nach einem Aufwärmlauf je zehn Wiederholungen, beim
nicht gestarteten KI-Lab je drei. Median in Millisekunden. Gemessen wurde die
Ausführung der Seite ohne Browserdarstellung, Netzwerk zum Modell oder neue KI-Aufträge.

| Seite | Vorher | Nachher |
|---|---:|---:|
| Startseite | 113,3 | 74,5 |
| Planung ohne geladenen Entwurf | 208,8 | 222,6 |
| Durchführung | 138,1 | 138,1 |
| Kontrolle, Stand | 420,3 | 195,5 |
| Abschluss | 166,1 | 172,4 |
| KI-Lab vor dem Start | 2.065,4 | 81,5 |

Bei Durchführung sank die Zahl der Aufrufe von `check_plan` pro Ausführung von
22 auf 2, bei Kontrolle von 14 auf 3. In beiden Fällen genügte ein Aufruf der
Prognose. Der Aufwand für Widgets und Tabellen bleibt bestehen. Für Planung
und Abschluss zeigt der Vergleich keinen Geschwindigkeitsgewinn.

Eine separate Serie mit 20 Wiederholungen ergab für die optimierte Version
folgende 95. Perzentile in Millisekunden (19. Messwert in aufsteigender Reihenfolge):
Startseite 96, Planung 306, Durchführung 117, Kontrolle 275, Abschluss 210,
KI-Lab 61. Diese Serie ist unabhängig vom Vergleich oben.

## KI-Lab

- Freier lokaler Port unter Windows, nur die Prüfung ohne Seite: Median
  2.005,85 ms mit HTTP (3 Messungen), 0,64 ms mit exklusiver Portprüfung
  (30 Messungen). Belegte Ports werden weiterhin per HTTP geprüft.
- Drei Serien mit je 30 gleichzeitigen Anfragen an HTML, CSS, JavaScript und
  Health auf dem Loopback-Interface. Auf demselben Servercode mit Warteschlange
  5 bzw. 64 sank das 95. Perzentil von 1.541,5 auf 57,9 ms. Ein Fehlschlag
  bei 90 Anfragen mit kleiner Warteschlange, keiner bei 90 mit großer.
- Der Test `test_concurrent_pilot_saves_and_reconnect` verwendet 30 getrennte
  Pilotsitzungen und eine temporäre SQLite-Datenbank. Er prüft Speichern,
  erneutes Lesen, Blockwechsel, Abgabe und die Ablehnung alter und doppelter
  Anfragen in der manuellen Runde. Es wurden keine KI-Anfragen gesendet.
- In Chrome wurden Uhrabgleich, automatische Speicherung und Wiederherstellung
  einer Auswahl nach dem Neuladen geprüft. Keine Aussage über 30 gleichzeitige
  Modellaufrufe, ein Schulnetz oder eine vollständige Studie mit Personen.

## Nachprüfung

Im Verzeichnis `04-Prototyp/pm_agent` unter PowerShell mit installiertem Chrome:

```powershell
uv run --locked --group browser ruff check .
uv run --locked --group browser ruff format --check .
$env:PM_BROWSERS = "chrome"
uv run --locked --group browser pytest -q -rs -k "not test_agent_live"
Set-Location ../ki_lab
python -m unittest discover -s tests
node --check web/app.js
```

Die Regressionstests prüfen die Wiederverwendung von Berechnungen, die Trennung
bei Team- und Datumswechsel, Dateisperren über Prozessgrenzen, Sicherungen,
beschädigte Protokolle und den Schutz vor doppelten Anfragen. Bei der manuellen
Kontrolle alle drei Diagrammreiter und das Gantt-Diagramm im geöffneten Plan
aufrufen. Auf die gerenderte Grafik im Vega-Container warten (SVG oder Canvas).

Das Abbrechen stoppt die lokale Verarbeitung. Eine laufende Provider-Anfrage
kann weiter Kosten verursachen. Die Messung belegt weder eine Beschleunigung
realer Modellantworten noch eine hundertfache Beschleunigung des Gesamtsystems.
