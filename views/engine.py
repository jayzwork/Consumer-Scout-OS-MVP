from __future__ import annotations

import streamlit as st

from scout import config, workflows
from scout.seed_data.engine import SIGNAL
from scout.ui import components as ui
from scout.ui import sections

r = ui.repo()
ui.header(
    "Thesis-to-Opportunity Engine",
    "Start with one observation about consumers. Finish with companies to assess, a thesis and a plan to test it.",
)

if "engine_text" not in st.session_state:
    st.session_state["engine_text"] = SIGNAL
text = st.text_area(
    "Consumer observation",
    value=st.session_state["engine_text"],
    height=90,
    max_chars=1500,
    help="Describe a behaviour, not a company. For example: who is changing what, and why.",
)
if text != st.session_state["engine_text"]:  # a new observation should not keep showing the old analysis
    st.session_state["engine_run_id"] = None
st.session_state["engine_text"] = text

runs = r.db.query("SELECT * FROM engine_runs ORDER BY id DESC")
if len(text.strip()) < 15:
    ui.empty("Write at least one full sentence to continue.")
    st.stop()

matched = r.match_companies(text)
names = {c["id"]: c["name"] for c in r.companies(sort="Name")}
chosen = st.multiselect(
    "Companies to consider",
    list(names),
    default=[c["id"] for c in matched],
    format_func=names.get,
    max_selections=12,
    key=f"cands_{hash(text)}",
    help="Preselected by keyword match against the database. Add or remove any tracked company.",
)
extra = st.text_input("Anything the analysis should focus on (optional)", max_chars=400)

result = ui.ai_button(
    "Develop this opportunity",
    "engine_run",
    lambda: workflows.candidates_request(r, "engine", text.strip(), r.companies(company_ids=chosen) if chosen else [], extra),
    r,
    primary=True,
)
if result:
    run_id = workflows.save_engine_run(r, text.strip(), result.output)
    st.session_state["engine_run_id"] = run_id
    st.rerun()

saved = next((x for x in runs if x["signal_text"].strip() == text.strip()), None)
if "engine_run_id" in st.session_state and st.session_state["engine_run_id"]:
    saved = next((x for x in runs if x["id"] == st.session_state["engine_run_id"]), saved)

options = [None] + [x["id"] for x in runs]
titles = {None: "New observation (no saved analysis)", **{x["id"]: f"{x['title']} ({ui.day(x['created_at'])})" for x in runs}}
if runs:
    current = saved["id"] if saved else None
    pick = st.selectbox("Saved analyses", options, index=options.index(current), format_func=titles.get, key=f"runs_{current}")
    if pick != current:
        st.session_state["engine_run_id"] = pick
        st.session_state["engine_text"] = next((x["signal_text"] for x in runs if x["id"] == pick), "")
        st.rerun()

st.divider()
if saved:
    if saved["signal_text"].strip() != text.strip():
        ui.note(f"Showing the saved analysis for: “{saved['signal_text']}”")
    st.header(saved["title"])
    ui.provenance(saved["origin"], saved["created_at"])
    a, b, c = st.columns([1, 1, 3], vertical_alignment="center")
    with a.popover("Save as a trend", width="stretch"):
        with st.form("to_trend", border=False):
            category = st.selectbox("Trend category", config.TREND_CATEGORIES)
            momentum = st.selectbox("Momentum", config.MOMENTUM)
            if st.form_submit_button("Create trend", type="primary"):

                def create() -> None:
                    st.session_state["trend_id"] = workflows.trend_from_engine(r, saved, category, momentum)

                before = st.session_state.get("trend_id")
                ui.guarded(create, rerun=False)
                if st.session_state.get("trend_id") != before:
                    ui.go("trends")
    if b.button("Delete analysis", width="stretch"):
        r.db.delete("engine_runs", saved["id"])
        st.session_state["engine_run_id"] = None
        ui.flash("Analysis deleted")
        st.rerun()
    sections.engine_output(r, saved)
else:
    st.header("Working view without AI")
    ui.note(
        "This part uses keyword matching and a standard checklist. It is not an analysis of your observation. Run the "
        "engine with Claude for the full seven steps, or open the saved protein example above."
    )
    st.subheader("Tracked companies that match")
    if matched:
        for c in matched:
            with st.container(border=True):
                ui.link(c["name"], "companies", f"m_{c['id']}", company_id=c["id"])
                score = f"{c['overall']:.1f}/100" if c["overall"] is not None else "not scored"
                ui.h(
                    f'<div class="cs-meta">Matched on: {ui.esc(", ".join(c["matched"]))}. Score {score}.</div>'
                    f'<div class="cs-body">{ui.esc(c["description"] or "")}</div>'
                )
    else:
        ui.empty("No tracked company matches these words. Try naming the product or category, or choose companies above.")
    a, b = st.columns(2, gap="large")
    with a:
        st.subheader("Standard validation checklist")
        ui.bullets(workflows.STANDARD_CHECKS)
    with b:
        st.subheader("Standard founder questions")
        ui.bullets(workflows.STANDARD_QUESTIONS)
