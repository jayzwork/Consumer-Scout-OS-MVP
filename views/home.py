from __future__ import annotations

import streamlit as st

from scout import config
from scout.ui import components as ui

r = ui.repo()
ui.show_flashes()
ui.h(f"""<div class="cs-hero"><h1>{config.APP_NAME}</h1><p class="tagline">{config.TAGLINE}</p>
<p>{config.DESCRIPTION} It takes an observation about how Indian consumers are changing and turns it into a company to
study, a thesis to argue with, and a list of questions for the founder.</p></div>""")

a, b, c, _ = st.columns([1.25, 1.25, 1.35, 2.2])
if a.button("Start the guided demo", type="primary", width="stretch"):
    ui.go("demo", start_demo=True, demo_step=0)
if b.button("Open the workspace", width="stretch"):
    ui.go("overview")
if c.button("Test your own observation", width="stretch"):
    ui.go("engine")

ui.h("""<div style="height:.8rem"></div><div class="cs-flow">
<div><b>Consumer signal</b><span>A dated, sourced change in what people buy or do</span></div>
<div><b>Emerging trend</b><span>Several signals, with evidence for and against</span></div>
<div><b>Company discovery</b><span>Tracked companies matched to the trend</span></div>
<div><b>Business analysis</b><span>Model, unit economics and a transparent score</span></div>
<div><b>Investment thesis</b><span>Sixteen sections, then a sceptic's reply</span></div>
<div><b>Founder pipeline</b><span>Next steps, meetings and activity</span></div></div>""")

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("What it does differently")
    ui.bullets(
        [
            "Every claim carries one of five evidence labels, from verified fact to unknown, with a link to its source.",
            "Scores show their reasoning and what is missing. A high score with weak evidence says so.",
            "Each thesis can be challenged by a sceptical investment committee member before anyone acts on it.",
            "Claude works from the evidence ledger. Code removes any reference or company it was not given.",
            "It works without an API key. Stored research, scoring, economics, pipeline and exports do not need one.",
        ]
    )
with right:
    st.subheader("In the database now")
    counts = {t: r.db.scalar(f"SELECT COUNT(*) FROM {t}") for t in ("companies", "trends", "signals", "evidence", "sources")}
    ui.facts(
        [
            ("Companies", str(counts["companies"])),
            ("Trends", str(counts["trends"])),
            ("Signals", str(counts["signals"])),
            ("Evidence items", str(counts["evidence"])),
            ("Sources", str(counts["sources"])),
        ]
    )
st.caption(config.SEED_DISCLAIMER)
