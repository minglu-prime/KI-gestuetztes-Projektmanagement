"""Page "Projektstand" (view "Team"): where the whole project stands, for every member.
The same numbers and the same forecast the project lead sees, without anything to change."""

from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from pm_agent.tracking import evaluate, forecast, hours_text, load, member_status_hours, percent
from pm_agent.ui import as_text, forecast_chart, heading, on_panel
from pm_agent.workbench import InputError

me = st.session_state.get("me")
st.header("Projektstand")
st.caption(
    "Wo das ganze Projekt steht: dieselben Zahlen und dieselbe Prognose, die die "
    "Projektleitung sieht. Python rechnet sie aus dem übernommenen Plan und dem Stand, den "
    "jedes Teammitglied einträgt."
)
try:
    tracking = load()
except InputError as err:
    st.error(f"Das übernommene Projekt konnte nicht gelesen werden: {as_text(str(err))}")
    st.stop()
if tracking is None:
    st.info(
        "Noch kein Projekt übernommen. Sobald die Projektleitung einen Plan übernimmt, "
        "steht er hier."
    )
    st.stop()

result = evaluate(tracking, st.session_state.get("course_date") or date.today())
outlook = forecast(tracking, result.today)
st.markdown(f"**{as_text(tracking.project.idea)}**")
a, b, c, d = st.columns(4)
a.metric("Aufgaben", len(result.tasks))
b.metric("Fortschritt", percent(result.progress))
c.metric("Im Verzug", len(result.overdue))
d.metric(
    "Voraussichtliches Ende",
    f"{outlook.end:%d.%m.%Y}" if outlook.end else ("–" if outlook.problem else "fertig"),
)
st.caption(f"Deadline: {tracking.project.deadline:%d.%m.%Y}")

with st.container(border=True, key="panel-people"):
    heading("group", "Wer wie weit ist", python="rechnet")
    kinds = ["fertig", "in Arbeit", "offen"]
    rows = pd.DataFrame(
        [
            {
                **row,
                "Person": f"{row['Person']} (du)" if row["Person"] == me else row["Person"],
            }
            for row in member_status_hours(result)
        ]
    )
    if rows.empty:
        st.info("Es sind noch keine Stunden zugeordnet.")
        st.stop()
    # Use the same stack for both layers, so each label stays inside its segment.
    base = (
        alt.Chart(rows)
        .transform_stack(
            ["Start", "Ende"],
            stack="Stunden",
            groupby=["Person"],
            sort=[alt.SortField("Status", order="ascending")],
        )
        .transform_calculate(
            Mitte="(datum.Start + datum.Ende) / 2",
            Stundenwert="replace(toString(round(datum.Stunden * 10) / 10), '.', ',')",
        )
        .encode(
            y=alt.Y("Person:N", title=None, axis=alt.Axis(labelFontSize=14, labelColor="#18352d")),
            tooltip=["Person", "Status", alt.Tooltip("Stunden:Q")],
        )
    )
    bars = base.mark_bar(cornerRadius=3).encode(
        x=alt.X("Start:Q", title="Geplante Stunden", axis=alt.Axis(tickCount=5)),
        x2="Ende:Q",
        color=alt.Color(
            "Status:N",
            legend=alt.Legend(orient="bottom", title=None, columns=3, labelColor="#18352d"),
            scale=alt.Scale(domain=kinds, range=["#23654c", "#cf902d", "#c5d1db"]),
        ),
    )
    labels = base.mark_text(fontSize=13, fontWeight="bold").encode(
        x=alt.X("Mitte:Q", title="Geplante Stunden"),
        text=alt.condition(
            "scale('x', datum.Ende) - scale('x', datum.Start) > 9 * length(datum.Stundenwert) + 6",
            alt.Text("Stundenwert:N"),
            alt.value(""),
        ),
        color=alt.condition(alt.datum.Status == "fertig", alt.value("white"), alt.value("#11251e")),
    )
    st.altair_chart(
        on_panel(
            bars + labels,
            "Balkendiagramm: je Person die geplanten Stunden ihrer Aufgaben, geteilt nach "
            "fertig, in Arbeit und offen. Die Stunden stehen in der Tabelle darunter.",
            rows=len(result.by_member),
        ),
        width="stretch",
    )
    hours = rows.pivot(index="Person", columns="Status", values="Stunden")
    hours = hours.reindex(columns=kinds).fillna(0)
    hours["Gesamt"] = hours.sum(axis=1)
    st.table(hours.map(hours_text).rename(index=as_text).reset_index(), hide_index=True)

with st.container(border=True, key="panel-outlook"):
    heading("event", "Plan und Prognose", python="plant den Rest ab heute neu ein")
    if outlook.problem:
        st.caption(f"Keine Prognose: {as_text(outlook.problem)}")
    elif outlook.end is None:
        st.caption("Alle Aufgaben sind fertig.")
    else:
        st.altair_chart(forecast_chart(tracking, result, outlook), width="stretch")
