"""Page "Startseite": what the site offers and where the current project stands."""

from datetime import date

import streamlit as st

from pm_agent.tracking import evaluate, forecast, load, next_step, percent
from pm_agent.ui import JOURNEY, PAGES, as_text, heading, overrun_text
from pm_agent.workbench import InputError

# How every agent works, as the diagram next to the headline (styled in assets/style.css).
FLOW = """
<div class="flow">
  <div class="flow-top"><span>SO ARBEITET JEDER AGENT</span><span>01 – 03</span></div>
  <div class="flow-nodes">
    <div class="flow-node"><strong>1</strong><span class="role agent"><b>AGENT</b></span>
      schlägt vor</div>
    <div class="flow-node"><strong>2</strong><span class="role python"><b>PYTHON</b></span>
      prüft nach</div>
    <div class="flow-node"><strong>3</strong><span class="role du"><b>DU</b></span>
      entscheidest</div>
  </div>
  <div class="flow-result">
    Kein Ergebnis ohne deterministische Prüfung. Was sie ablehnt, geht mit Begründung zurück
    an den Agenten. Auf jeder Agentenseite zeigen diese drei Marken, wer gerade handelt.
  </div>
</div>
"""

# The opening of the Startseite (assets/style.css): tiles lean towards the pointer, and
# the numbers of the project count up once they scroll into view. Not with reduced motion.
OPENING = """
<script>
(() => {
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  if (!window.pmTilt) {
    window.pmTilt = true;
    const lean = ".st-key-page-startseite :is([class*='st-key-tile-'], .st-key-card-lab)";
    document.addEventListener("pointermove", (e) => {
      const card = e.target.closest && e.target.closest(lean);
      if (!card || still.matches) return;
      const r = card.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
      card.style.setProperty("--px", (x - 0.5).toFixed(3));
      card.style.setProperty("--py", (y - 0.5).toFixed(3));
    });
  }
  if (still.matches) return;
  const count = (text) => {
    const match = /^(\\d+)( %)?$/.exec(text.nodeValue.trim());
    if (!match || match[1] === "0") return;
    const end = Number(match[1]), unit = match[2] || "", start = performance.now();
    const tick = (now) => {
      // A frame's time can lie just before the start: below 0 the count went to -1.
      const k = Math.min(1, Math.max(0, (now - start) / 1400));
      text.nodeValue = Math.round(end * (1 - Math.pow(1 - k, 4))) + unit;
      if (k < 1) requestAnimationFrame(tick);
    };
    text.nodeValue = "0" + unit;
    requestAnimationFrame(tick);
  };
  const seen = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      seen.unobserve(entry.target);
      count(entry.target.firstChild);
    }
  }, { threshold: 0.8 });
  // The numbers come after this script: watch for them a few seconds.
  const find = () => {
    for (const p of document.querySelectorAll(
      ".st-key-page-startseite .st-key-project [data-testid='stMetricValue'] p:not([data-counted])"
    )) {
      if (!p.firstChild) continue;
      p.dataset.counted = "1";
      seen.observe(p);
    }
  };
  const watch = new MutationObserver(find);
  watch.observe(document.body, { childList: true, subtree: true });
  setTimeout(() => watch.disconnect(), 5000);
  find();
})();
</script>
"""

try:
    tracking, unreadable = load(), None
except InputError as err:
    tracking, unreadable = None, str(err)

with st.container(key="hero"):
    words, diagram = st.columns([3, 2], gap="large", vertical_alignment="center")
    with words:
        st.title("Der Agent schlägt vor. *Du entscheidest.*")
        st.html(
            '<p class="lead">Diese Seite zeigt an einem Softwareprojekt, welche Aufgaben des '
            "Projektmanagements ein KI-Agent übernehmen kann: vom Projektauftrag über Planung, "
            "Durchführung und Kontrolle bis zur nächsten Iteration.</p>"
        )
        with st.container(horizontal=True):
            # The first step while there is no project; with one, its next step below leads.
            first = "primary" if tracking is None else "secondary"
            if st.button("Projekt planen", type=first, icon=":material/arrow_forward:"):
                st.switch_page("views/planung.py")
            if st.button("KI-Lab öffnen", icon=":material/science:"):
                st.switch_page("views/ki_lab.py")
    diagram.html(FLOW + OPENING, unsafe_allow_javascript=True)

with st.container(key="project"):
    st.subheader("Aktuelles Projekt")
    if unreadable:
        st.error(f"Das übernommene Projekt konnte nicht gelesen werden: {as_text(unreadable)}")
    else:
        if tracking is None:
            st.info("Noch kein Projekt übernommen.")
            st.caption(
                "Erstelle einen Plan auf der Seite Planung und übernimm ihn dort im Schritt "
                "Übernehmen."
            )
        else:
            result = evaluate(tracking, st.session_state.get("course_date") or date.today())
            st.markdown(f"**{as_text(tracking.project.idea)}**")
            outlook = forecast(tracking, result.today)
            # The end as a tile like the others: a red verdict box on the home page was too
            # loud (project lead, 25.11.2026). The line below says what it means.
            a, b, c, d = st.columns(4)
            a.metric("Aufgaben", len(result.tasks))
            b.metric("Fortschritt", percent(result.progress))
            c.metric("Im Verzug", len(result.overdue))
            end = "–" if outlook.problem else "fertig"  # no forecast, or nothing left
            d.metric("Voraussichtliches Ende", f"{outlook.end:%d.%m.%Y}" if outlook.end else end)
            # The box said this too; "im Plan" alone would hide it.
            if over := overrun_text(result):
                st.caption(over)
            advice, where = next_step(tracking, result.today)  # with its reason
            st.markdown(f"**Als Nächstes:** {as_text(advice)}")
            # The button for the page the advice points to is the primary one.
            with st.container(horizontal=True):
                if st.button(
                    "Fortschritt ansehen",
                    icon=":material/task_alt:",
                    type="primary" if where == "durchfuehrung" else "secondary",
                ):
                    st.switch_page("views/durchfuehrung.py")
                if st.button(
                    "Stand prüfen",
                    icon=":material/monitoring:",
                    type="primary" if where == "kontrolle" else "secondary",
                ):
                    st.switch_page("views/kontrolle.py")
                # Only when open defects are what is next: then they block the end.
                if where == "testlauf" and st.button(
                    "Fehler beheben", icon=":material/bug_report:", type="primary"
                ):
                    st.switch_page("views/testlauf.py")
                if where == "abschluss" and st.button(
                    "Projekt abschließen", icon=":material/flag_circle:", type="primary"
                ):
                    st.switch_page("views/abschluss.py")

with st.container(key="lifecycle"):
    st.subheader("Der ganze Ablauf")
    st.caption(
        "Alle Schritte in der Reihenfolge des Projektpfads. Schritte vor der Planung dürfen "
        "übersprungen werden."
    )
    with st.container(horizontal=True, key="steps"):
        for number, (key, name, hint) in enumerate(JOURNEY, start=1):
            with st.container(border=True, key=f"tile-{key}"):
                st.html(f'<p class="card-number">{number:02d}</p>')
                st.page_link(PAGES[key][0], label=name)
                st.caption(hint)

with st.container(key="lab"):
    with st.container(border=True, key="card-lab"):
        heading("science", "KI-Lab")
        st.write(
            "Kontrollierter Vergleich: dieselbe Art von Planungsaufgabe einmal ohne und einmal "
            "mit KI-Hilfe, mit Zeitlimit und Protokoll."
        )
        st.page_link("views/ki_lab.py", label="KI-Lab öffnen", icon=":material/arrow_forward:")
