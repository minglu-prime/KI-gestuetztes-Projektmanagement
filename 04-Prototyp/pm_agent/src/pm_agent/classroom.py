"""Build an offline, read-only presentation from the selected local agent logs."""

import json
from datetime import date, datetime
from html import escape
from pathlib import Path

from pm_agent import planning, workbench
from pm_agent.models import ControlReport, Requirement
from pm_agent.tracking import Tracking, has_progress


def replay_start(plan: Tracking, stamp: str) -> date | None:
    """Only replay the explicitly selected, untouched classroom baseline."""
    if plan.adopted.isoformat() != stamp or has_progress(plan):
        return None
    if any(
        (
            plan.retros,
            plan.results,
            plan.defects,
            plan.signoffs,
            plan.lessons,
            plan.operations,
            plan.incidents,
        )
    ):
        return None
    return plan.project.start_date


def report_date(value: str) -> datetime:
    return datetime.strptime(value, "%d.%m.%Y" if "." in value else "%Y-%m-%d")


def snapshot(path: Path) -> str:
    data = json.loads(path.read_bytes())
    if data.get("outcome") == "error":
        return ""
    when = datetime.fromisoformat(data["started"]).strftime("%d.%m.%Y · %H:%M")
    if path.name.startswith("run-"):
        project, team, plan, _ = workbench.load_run(path)
        needs = [Requirement.model_validate(r) for r in data.get("requirements", [])]
        check = planning.check_plan(plan, team, project, requirements=needs or None)
        title = f"Planung · {len(plan.tasks)} Aufgaben"
        dates = {item.task_id: item for item in check.schedule}
        owners = {item.task_id: item.member for item in plan.assignments}
        body = f"<p>{escape(project.idea)}</p>"
        for message in check.errors + check.warnings:
            body += f"<p>{escape(message)}</p>"
        for task in plan.tasks:
            slot = dates.get(task.id)
            period = f"{slot.start:%d.%m.} – {slot.end:%d.%m.%Y}" if slot else "Offen"
            body += (
                f"<p><b>{escape(task.id)} · {escape(task.title)}</b><br>"
                f"{escape(owners.get(task.id, 'Offen'))} · {period}</p>"
            )
    else:
        report = ControlReport.model_validate(data["result"])
        title = f"Kontrolle · {report.assessment}"
        day = report_date(data["input"]["stand"])
        body = f"<p>Projektstand vom {day:%d.%m.%Y}</p><h3>Feststellungen</h3>"
        for finding in report.findings:
            body += f"<p>{escape(finding.observation)}</p>"
        body += "<h3>Gegenmaßnahmen</h3>"
        for measure in report.measures:
            body += (
                f"<p><b>{escape(', '.join(measure.task_ids))}</b> · "
                f"{escape(measure.action)}<br>{escape(measure.effect)}</p>"
            )
    duration = (
        str(data["seconds"]).replace(".", ",") + " s"
        if data.get("seconds") is not None
        else "Dauer nicht erfasst"
    )
    return (
        f"<details><summary>{escape(title)} · {when}</summary>"
        f"<small>{escape(path.name)} · {escape(duration)}</small>{body}</details>"
    )


def build(folder: Path) -> str:
    page = """<!doctype html><html lang="de"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PM-Agent · Historische Ergebnisse</title>
<style>body{font:20px/1.5 system-ui;color:#18352d;background:#f5f6f0;margin:5% auto;
max-width:1050px;padding:0 4%;overflow-wrap:anywhere}
details{background:white;border:1px solid #c4d5ca;border-radius:12px;margin:12px 0;padding:18px}
summary{cursor:pointer;font-weight:600}small{color:#435b51}p{margin:15px 0}</style>
<h1>PM-Agent · Historische Ergebnisse</h1>
<p>Gespeicherte Agentenläufe. Die Termine beziehen sich auf den jeweiligen Projektstand.
Ein Klick öffnet die Aufzeichnung offline.</p>"""
    for pattern, label in [("run-*.json", "Planung"), ("kontrolle-*.json", "Kontrolle")]:
        page += f"<h2>{label}</h2>"
        entries = []
        for path in sorted(folder.glob(pattern), reverse=True):
            try:
                entries.append(snapshot(path))
            except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
                print(f"{path.name}: {type(exc).__name__}")
                entries.append(f"<p>{escape(path.name)} konnte nicht gelesen werden.</p>")
        page += "".join(entries) or "<p>Kein gespeichertes Ergebnis.</p>"
    return page + "</html>"


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    target = root / "logs" / "Historie.html"
    target.parent.mkdir(exist_ok=True)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(build(target.parent), encoding="utf-8")
    temporary.replace(target)
