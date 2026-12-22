from __future__ import annotations

import streamlit as st

from scout import demo
from scout.ai.schemas import BUSINESS_FIELDS
from scout.economics import EconomicsInputs, calculate
from scout.models import PipelineIn
from scout.ui import charts, sections
from scout.ui import components as ui
from scout.ui.components import esc

r = ui.repo()
ui.header("Guided Demo", "From one protein signal to a founder pipeline in eleven steps. About six minutes. No live AI calls.")
d = demo.load(r)
if d is None:
    ui.empty("The demo needs some seed records that have been deleted or changed. Reset to the seed dataset in Settings to run it.")
    if st.button("Open Settings"):
        ui.go("settings")
    st.stop()

total = len(demo.STEPS)
step = min(max(int(st.session_state.get("demo_step", 0)), 0), total - 1)


def move(to: int) -> None:
    st.session_state["demo_step"] = to


def controls(where: str) -> None:
    a, b, c = st.columns([1, 1, 4], vertical_alignment="center")
    a.button("Back", key=f"back_{where}", on_click=move, args=(step - 1,), disabled=step == 0, width="stretch")
    if step < total - 1:
        b.button("Next", key=f"next_{where}", on_click=move, args=(step + 1,), type="primary", width="stretch")
    else:
        b.button("Start again", key=f"again_{where}", on_click=move, args=(0,), width="stretch")
    c.caption(f"Step {step + 1} of {total}. Prepared research from the seed dataset, dated 22 December 2026.")


st.progress((step + 1) / total)
controls("top")
title, lead = demo.STEPS[step]
st.header(f"{step + 1}. {title}")
ui.h(f'<p class="cs-sub">{esc(lead)}</p>')
index = ui.ref_index(r.evidence())

if step == 0:
    for s in d.signals[:3]:
        with st.container(border=True):
            ui.h(
                f'<div class="cs-title">{ui.ext(s["url"], s["headline"])}</div><div class="cs-meta">{esc(s["publisher"])}, '
                f"{ui.day(s['published_date'])}. Retrieved {ui.day(s['retrieved_date'])}.</div>"
            )
            ui.body(s["summary"])
            ui.h(f'<div class="cs-body"><b>Why it matters:</b> {esc(s["why_it_matters"])}</div>')
elif step == 1:
    t = d.trend
    ui.h(f'<div class="cs-title">{esc(t["name"])}</div>')
    ui.tags(t["momentum"], t["category"])
    ui.facts(
        [
            ("Behaviour change", t["behaviour_change"]),
            ("Target segment", t["segment"]),
            ("Investment implications", t["investment_implications"]),
            ("Market size", t["market_size_note"]),
        ]
    )
    ledger = r.evidence(trend_id=t["id"])
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("**Supports the trend**")
        ui.ledger([e for e in ledger if e["direction"] == "supports"][:4])
    with b:
        st.markdown("**Challenges the trend**")
        ui.ledger([e for e in ledger if e["direction"] == "challenges"][:4])
elif step == 2:
    ui.note(f"Observation: {d.engine['signal_text']}")
    sections.engine_companies(r, d.engine["output"]["companies"], "demo")
    ui.link("See the full engine output", "engine", "demo_engine", engine_run_id=d.engine["id"], engine_text=d.engine["signal_text"])
elif step == 3:
    fields = (
        ("positioning", "Positioning"),
        ("pricing", "Pricing"),
        ("distribution_channels", "Distribution"),
        ("advantages", "Advantages"),
        ("risks", "Risks"),
    )
    ui.table(
        [""] + [c["name"] for c in d.compare],
        [[f"<span class='cs-meta'>{esc(label)}</span>"] + [esc(c[key] or "Unavailable") for c in d.compare] for key, label in fields],
    )
    charts.show(charts.dimension_comparison(d.compare), "demo_cmp", "Grouped bars comparing three companies by score dimension")
elif step == 4:
    analysis = d.focus["business_analysis"]
    ui.table(
        ["Area", "Assessment"],
        [
            [
                f"<b>{esc(name)}</b>",
                ui.evidence_tag(analysis[k]["type"]) + esc(analysis[k]["text"]) + ui.refs_html(analysis[k]["refs"], index),
            ]
            for k, name in BUSINESS_FIELDS.items()
            if k in analysis
        ],
    )
elif step == 5:
    base = EconomicsInputs(**d.scenario["inputs"])
    ui.note(d.scenario["notes"])
    a, b = st.columns([1, 2], gap="large")
    with a:
        st.markdown("**Assumptions**")
        orders = st.slider("Orders per customer in 12 months", 1.0, 20.0, float(base.orders_per_customer), 0.5)
        cac = st.slider("Acquisition cost (₹)", 50, 1000, int(base.cac), 25)
        ui.facts(
            [
                ("Average order value", sections.rupees(base.aov)),
                ("Gross margin", f"{base.gross_margin_pct:g}%"),
                ("Variable cost per order", sections.rupees(base.variable_cost_per_order)),
            ]
        )
        st.caption("Move the sliders to see which assumption carries the case.")
    inputs = base.model_copy(update={"orders_per_customer": orders, "cac": float(cac)})
    with b:
        sections.economics_result(inputs, calculate(inputs))
    sections.formulas()
elif step == 6:
    c = d.focus
    ui.h(f'<div class="cs-kpi"><b>{c["overall"]:.1f} / 100</b><span>Preliminary analytical assessment for {esc(c["name"])}</span></div>')
    ui.tags(f"{c['confidence']} confidence", c["stage_fit"])
    ui.score_table(c["dimensions"], index)
    st.markdown("**Missing information**")
    ui.bullets(c["missing_information"])
elif step == 7:
    sections.conclusion_block(d.thesis)
    sections.memo(r, d.thesis, ["executive_summary", "why_now", "competitive_advantage", "key_risks", "recommendation"])
    ui.link("Read the full thesis and download the memo", "thesis", "demo_thesis", company_id=d.focus["id"])
elif step == 8:
    sections.challenge_block(r, d.thesis, d.challenge)
elif step == 9:
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("**Questions for the founders**")
        ui.bullets(d.engine["output"]["founder_questions"])
    with b:
        st.markdown("**Check beforehand**")
        ui.bullets(d.engine["output"]["founder_checklist"])
    ui.table(
        ["Question", "Evidence needed", "Threshold"],
        [[f"<b>{esc(v['question'])}</b>", esc(v["evidence_needed"]), esc(v["threshold"])] for v in d.engine["output"]["validation_plan"]],
    )
else:
    c = d.focus
    if c["pipeline_stage"]:
        st.success(f"{c['name']} is in the pipeline at {c['pipeline_stage']}.")
        a, b, _ = st.columns([1, 1, 3])
        if a.button("Open the pipeline", type="primary", width="stretch"):
            ui.go("pipeline")
        if b.button("Explore on your own", width="stretch"):
            ui.go("overview")
    else:
        ui.facts(
            [
                ("Company", c["name"]),
                ("Stage", "Priority Watchlist"),
                ("Priority", "High"),
                ("Next step", demo.NEXT_STEP),
                ("Decision", d.thesis["conclusion"]),
            ]
        )
        if st.button("Add Protein Pantry to the pipeline", type="primary"):
            ui.guarded(
                lambda: r.save_pipeline(
                    c["id"],
                    PipelineIn(stage="Priority Watchlist", priority="High", research_status="In progress", next_step=demo.NEXT_STEP),
                ),
                f"{c['name']} added to the pipeline",
            )
if step >= 4:
    st.divider()
    controls("bottom")
