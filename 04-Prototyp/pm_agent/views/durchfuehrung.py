"""Page "Durchführung": progress per task as the team recorded it, the status report, and
project documents from templates."""

from datetime import date

import pandas as pd
import streamlit as st

from pm_agent import followup
from pm_agent.tracking import (
    NO_WEEK_AHEAD,
    NOTHING_AHEAD,
    NOTHING_LEFT,
    PROGRESS_COLUMNS,
    demo_this_week,
    evaluate,
    forecast,
    percent,
    progress_rows,
    status_report,
    week_ahead,
    work_packages,
)
from pm_agent.ui import (
    PROGRESS_CONFIG,
    adopted_project,
    as_text,
    chip,
    comparison_card,
    consent,
    forecast_verdict,
    heading,
    history_table,
    run_with_progress,
    strip,
    verdict,
)

state = st.session_state

st.header("Durchführung")
st.caption(
    "Den Fortschritt des Teams sehen, den Stand vom Agenten zusammenfassen lassen und "
    "Projektdokumente aus Vorlagen füllen. Alle Zahlen rechnet Python aus dem übernommenen Plan "
    "und dem Stand, den das Team einträgt."
)
tracking = adopted_project()
if tracking is None:
    st.stop()

# Where the project stands, from the saved progress: the forecast first.
result = evaluate(tracking, st.session_state.get("course_date") or date.today())
outlook = forecast(tracking, result.today)
verdict(*forecast_verdict(outlook, tracking.project.deadline, result))
finished = sum(t.status == "fertig" for t in result.tasks)
running = sum(t.status == "in Arbeit" for t in result.tasks)
late = len(result.overdue)
st.html(
    strip(
        chip(
            f"{finished} von {len(result.tasks)} Aufgaben fertig",
            "on" if finished == len(result.tasks) else "",
        ),
        chip(f"{running} in Arbeit", "on" if running else ""),
        chip(f"{late} im Verzug", "warn") if late else chip("Kein Verzug", "on"),
    )
)
st.markdown(f"**{as_text(tracking.project.idea)}**")
st.progress(result.progress, text=f"{percent(result.progress)} der Planstunden fertig")
st.caption(f"Übernommen am {tracking.adopted:%d.%m.%Y %H:%M} · {len(tracking.plan.tasks)} Aufgaben")

with st.container(border=True, key="panel-ahead"):
    heading(
        "event_upcoming",
        "Die nächsten fünf Arbeitstage",
        python="plant aus dem Fortschritt des Teams voraus",
    )
    ahead = week_ahead(tracking, result.today)
    demo = demo_this_week(tracking, result.today)
    if demo:
        st.info(as_text(demo), icon=":material/slideshow:")
    if outlook.problem:
        st.error(
            f"{NO_WEEK_AHEAD} {outlook.problem}. Prüfe Status und Rest-Stunden in der Tabelle "
            "unten; das Team korrigiert sie in „Mein Bereich“ (Ansicht Team)."
        )
    elif outlook.end is None:
        st.success(NOTHING_LEFT)
    elif not ahead:
        # Reachable when everyone with unfinished work is away for the whole time.
        st.info(NOTHING_AHEAD)
    else:
        st.dataframe(pd.DataFrame(ahead), hide_index=True)
        st.caption(
            "Was laut Prognose bis in fünf Arbeitstagen beginnt, je Person in der Reihenfolge "
            "der Arbeit. Die Prognose plant alles Unfertige ab heute neu ein."
        )

with st.container(border=True, key="panel-progress"):
    heading("edit_note", "Fortschritt", python="zeigt, was das Team eingetragen hat")
    st.dataframe(
        pd.DataFrame(progress_rows(tracking, result.today), columns=PROGRESS_COLUMNS),
        hide_index=True,
        width="stretch",
        column_config=PROGRESS_CONFIG,
    )
    st.caption(
        "Status, Ist-Stunden und Rest trägt jedes Teammitglied für seine Aufgaben selbst ein "
        "(Ansicht Team, Mein Bereich). „Prognose Ende“ zeigt, wann die Aufgabe nach heutigem "
        "Stand fertig wird."
    )
    history_table(tracking)

with st.container(border=True, key="panel-agent"):
    heading(
        "smart_toy",
        "Durchführungs-Agent",
        agent="schreibt einen Vorschlag",
        python="prüft ihn",
        du="entscheidest, was gilt",
    )
    st.caption(
        "Der Agent schlägt aus Plan und gespeichertem Fortschritt die Zusammenfassung und die "
        "nächsten Schritte für den Statusbericht vor. Python nimmt den Vorschlag nur an, wenn "
        "jede Aufgabe im Verzug einen nächsten Schritt hat. Was davon gilt, entscheidest du."
    )
    agreed = consent("consent_durchfuehrung")
    if st.button(
        "Zusammenfassung mit dem Agenten vorschlagen",
        icon=":material/play_arrow:",
        disabled=not agreed,
    ):
        proposed = run_with_progress(
            "Der Agent schreibt die Zusammenfassung …",
            lambda on_round: followup.run_status_summary(tracking, result.today, on_round=on_round),
        )
        if proposed is not None:
            state.status_summary = (tracking, proposed)
    summary = None
    if "status_summary" in state:
        basis, summary = state.status_summary
        if basis != tracking:
            summary = None
            st.info("Der Fortschritt hat sich seit dem Vorschlag geändert. Lass ihn neu erstellen.")
    if summary is not None:
        with st.container(border=True, key="preview-summary"):
            st.markdown(as_text(summary.summary))
            for step in summary.next_steps:
                st.markdown(f"- **{as_text(step.task_id)}:** {as_text(step.action)}")
        st.caption("Der Vorschlag steht jetzt auch im Statusbericht unten.")

comparison_card("durchfuehrung")

with st.container(border=True, key="panel-documents"):
    heading("description", "Dokumente aus Vorlagen", python="füllt sie aus")
    st.caption("Gefüllt aus dem übernommenen Plan und dem gespeicherten Fortschritt.")
    documents = {
        "Statusbericht": ("statusbericht", status_report(tracking, result, summary)),
        "Arbeitspaketbeschreibungen": ("arbeitspakete", work_packages(tracking, result.today)),
    }
    chosen = st.radio("Vorlage", list(documents), horizontal=True)
    file_stem, text = documents[chosen]
    st.download_button(
        f"{chosen} als Markdown herunterladen",
        text,
        file_name=f"{file_stem}-{result.today:%Y%m%d}.md",
        mime="text/markdown",
        icon=":material/download:",
    )

if st.button("Weiter zur Kontrolle", icon=":material/arrow_forward:"):
    st.switch_page("views/kontrolle.py")
