from __future__ import annotations

from dataclasses import asdict
from datetime import date
from typing import Any

import streamlit as st

from scout import config, exports, workflows
from scout.ai.schemas import BUSINESS_FIELDS
from scout.economics import EconomicsInputs, calculate
from scout.models import CompanyIn, PipelineIn
from scout.ui import charts, forms, sections
from scout.ui import components as ui
from scout.ui.components import esc

r = ui.repo()
ui.header("Company Research", "Profile, business model, unit economics, competition and the evidence underneath.")
c = ui.company_picker(r)
if not c:
    st.stop()
cid = c["id"]
ledger = r.evidence(cid)
index = ui.ref_index(r.evidence())

a, b = st.columns([4, 1.3], vertical_alignment="center")
with a:
    st.header(c["name"])
    ui.body(c["description"])
    score = "Not scored" if c["overall"] is None else f"Score {c['overall']:.1f}/100"
    ui.tags(
        c["category"],
        c["funding_stage"],
        c["stage_fit"],
        score,
        f"{c['confidence']} confidence" if c["confidence"] else None,
        c["pipeline_stage"],
    )
with b:
    if st.button("Open thesis", width="stretch", type="primary"):
        ui.go("thesis", company_id=cid)
    if c["pipeline_stage"]:
        if st.button("View in pipeline", width="stretch"):
            ui.go("pipeline")
    elif st.button("Add to pipeline", width="stretch"):
        ui.guarded(lambda: r.save_pipeline(cid, PipelineIn(stage="Discovered")), f"{c['name']} added to the pipeline")


def profile_tab() -> None:
    source = r.db.get("sources", c["website_source_id"])
    site = ui.ext(c["website"], c["website"]) if c["website"] else None
    if site and source:
        site += f'<div class="cs-meta">Address taken from {ui.ext(source["url"], source["publisher"] + " company profile")}</div>'
    left, right = st.columns([3, 2], gap="large")
    with left:
        ui.facts(
            [("Website", site)]
            + [
                (label, esc(str(c[key])) if c[key] else None)
                for key, label in (
                    ("geography", "Location"),
                    ("founding_year", "Founded"),
                    ("business_model", "Business model"),
                    ("customer_segment", "Customer segment"),
                    ("product_offering", "Products"),
                    ("distribution_channels", "Distribution"),
                    ("funding_stage", "Funding stage"),
                    ("funding_summary", "Funding notes"),
                    ("known_investors", "Known investors"),
                    ("competitors", "Competitors"),
                )
            ],
            raw=True,
        )
        ui.provenance(c["origin"], c["updated_at"])
    with right:
        st.markdown("**Founders**")
        founders = r.founders(cid)
        if not founders:
            ui.empty("Founder information unavailable.")
        for f in founders:
            src = f" {ui.ext(f['source_url'], 'Source: ' + f['publisher'])}" if f["source_url"] else ""
            ui.h(
                f'<div class="cs-title">{esc(f["name"])}</div><div class="cs-meta">{esc(f["role"] or "Role unavailable")}. '
                f"{esc(f['background'] or 'Background unavailable.')}{src}</div>"
            )
        with st.expander("Add a founder"), st.form("add_founder"):
            name, role = st.text_input("Name *"), st.text_input("Role")
            background = st.text_area("Background, from public information", height=80)
            if st.form_submit_button("Add founder"):
                ui.guarded(lambda: r.add_founder(cid, name, role, background), "Founder added")
        metrics = r.metrics(cid)
        st.markdown("**Reported figures**")
        if metrics:
            ui.table(
                ["Year", "Measure", "Rs crore", "Source"],
                [
                    [
                        esc(m["period"]),
                        esc(m["metric"].replace("_", " ").capitalize()),
                        f"{m['value_cr']:,.4g}" if m["value_cr"] < 1000 else f"{m['value_cr']:,.0f}",
                        ui.ext(m["source_url"], m["publisher"]),
                    ]
                    for m in metrics
                ],
                {2},
            )
        else:
            ui.empty("No reported financial figures were found.")
        trends = r.db.query(
            """SELECT t.id, t.name FROM trends t JOIN trend_companies x ON x.trend_id = t.id
                               WHERE x.company_id = ?""",
            [cid],
        )
        if trends:
            st.markdown("**Linked trends**")
            for t in trends:
                ui.link(t["name"], "trends", f"ct_{t['id']}", trend_id=t["id"])


def model_tab() -> None:
    analysis = c["business_analysis"] or {}
    if analysis:
        ui.table(
            ["Area", "Assessment"],
            [
                [
                    f"<b>{esc(title)}</b>",
                    ui.evidence_tag(analysis[k]["type"]) + esc(analysis[k]["text"]) + ui.refs_html(analysis[k]["refs"], index),
                ]
                for k, title in BUSINESS_FIELDS.items()
                if k in analysis
            ],
        )
    else:
        ui.empty("No business model analysis yet. Run it with Claude or write it below.")
    result = ui.ai_button("Analyse the business model with Claude", "bm", lambda: workflows.company_request(r, "business_model", cid), r)
    if result:
        ui.guarded(lambda: workflows.save_business_analysis(r, cid, result.output), "Business model analysis saved")
    with st.expander("Write or edit an area"), st.form("bm_edit"):
        key = st.selectbox("Area", list(BUSINESS_FIELDS), format_func=BUSINESS_FIELDS.get)
        text = st.text_area("Assessment", height=90, placeholder="Replaces the current text for this area")
        kind = st.selectbox("Evidence type", ["interpretation", "assumption", "unknown"], format_func=config.EVIDENCE_TYPES.get)
        st.caption("Sourced facts belong in the evidence ledger, where they carry a link.")
        if st.form_submit_button("Save area"):
            if not text.strip():
                st.error("Write an assessment first.")
            else:
                new = {**analysis, key: {"type": kind, "text": text.strip(), "refs": []}}
                ui.guarded(lambda: r.db.update("companies", cid, {"business_analysis": new}), "Saved")


def economics_tab() -> None:
    saved = r.db.query("SELECT * FROM economics_scenarios WHERE company_id = ? ORDER BY id", [cid])
    ui.note(
        "Every input here is a user-entered assumption. None of these numbers is reported by the company unless its evidence "
        "ledger says so."
    )
    left, right = st.columns([2, 3], gap="large")
    with left:
        names = {s["id"]: s["name"] for s in saved} | {0: "Blank scenario"}
        pick = st.selectbox("Start from", list(names), format_func=names.get, key=f"scn_{cid}_{len(saved)}")
        scenario = next((s for s in saved if s["id"] == pick), None)
        base = (
            EconomicsInputs(**scenario["inputs"])
            if scenario
            else EconomicsInputs(aov=500, gross_margin_pct=50, variable_cost_per_order=80, cac=400, orders_per_customer=4)
        )
        if scenario and scenario["notes"]:
            st.caption(ui.plain(scenario["notes"]))
        k = f"{cid}_{pick}"
        aov = st.number_input("Average order value (₹)", 1.0, 1_000_000.0, float(base.aov), 10.0, key=f"aov_{k}", format="%.0f")
        gm = st.number_input("Gross margin (%)", 0.0, 100.0, float(base.gross_margin_pct), 1.0, key=f"gm_{k}", format="%.1f")
        vc = st.number_input(
            "Variable cost per order (₹)",
            0.0,
            1_000_000.0,
            float(base.variable_cost_per_order),
            5.0,
            key=f"vc_{k}",
            format="%.0f",
            help="Delivery, payment fees, commission and returns. Not included in gross margin.",
        )
        cac = st.number_input("Customer acquisition cost (₹)", 0.0, 10_000_000.0, float(base.cac), 10.0, key=f"cac_{k}", format="%.0f")
        months = st.number_input("Period (months)", 1, 60, base.period_months, key=f"mo_{k}")
        mode = st.radio(
            "Orders per customer",
            ["direct", "repeat"],
            index=["direct", "repeat"].index(base.orders_mode),
            format_func={"direct": "Enter directly", "repeat": "Derive from repeat rate"}.get,
            horizontal=True,
            key=f"md_{k}",
        )
        extra: dict[str, Any] = {}
        if mode == "direct":
            extra["orders_per_customer"] = st.number_input(
                "Orders in the period", 1.0, 1000.0, float(base.orders_per_customer), 0.5, key=f"or_{k}", format="%.1f"
            )
        else:
            extra["repeat_rate_pct"] = st.number_input(
                "Repeat rate after each order (%)", 0.0, 100.0, float(base.repeat_rate_pct or 40), 1.0, key=f"rr_{k}"
            )
            extra["max_orders"] = st.number_input("Maximum orders in the period", 1, 1000, base.max_orders, key=f"mx_{k}")
        inputs = EconomicsInputs(
            aov=aov, gross_margin_pct=gm, variable_cost_per_order=vc, cac=cac, period_months=months, orders_mode=mode, **extra
        )
        with st.popover("Save scenario"), st.form("save_scn", border=False):
            name = st.text_input("Name", max_chars=80)
            why = st.text_input("Where do these assumptions come from?", max_chars=300)
            if st.form_submit_button("Save", type="primary"):
                if not name.strip():
                    st.error("Name the scenario.")
                elif any(s["name"].lower() == name.strip().lower() for s in saved):
                    st.error("A scenario with this name already exists.")
                else:
                    ui.guarded(
                        lambda: r.db.insert(
                            "economics_scenarios",
                            {"company_id": cid, "name": name.strip(), "inputs": inputs.model_dump(), "notes": why.strip() or None},
                        ),
                        "Scenario saved",
                    )
        if scenario and st.button("Delete this scenario", type="tertiary"):
            r.db.delete("economics_scenarios", scenario["id"])
            ui.flash("Scenario deleted")
            st.rerun()
    result = calculate(inputs)
    with right:
        sections.economics_result(inputs, result)
        sections.economics_sensitivity(inputs, result, "co")
        sections.formulas()
        out = ui.ai_button(
            "Interpret these numbers with Claude",
            "eco",
            lambda: workflows.economics_request(c["name"], inputs.model_dump(), asdict(result)),
            r,
        )
        if out:
            st.session_state[f"eco_{cid}"] = (inputs.model_dump(), out.output)
        stored = st.session_state.get(f"eco_{cid}")
        if stored and stored[0] == inputs.model_dump():
            text = stored[1]
            st.markdown(f"**{ui.plain(text['headline'])}**")
            ui.bullets(text["observations"])
            ui.facts(
                [
                    ("Most sensitive assumption", text["most_sensitive_assumption"]),
                    ("Break-even condition", text["break_even_condition"]),
                    ("To validate", "; ".join(text["assumptions_to_validate"])),
                ]
            )


def compare_tab() -> None:
    everyone = {x["id"]: x["name"] for x in r.companies(sort="Name") if x["id"] != cid}
    same = [x["id"] for x in r.companies(categories=[c["category"]]) if x["id"] != cid][:2]
    chosen = st.multiselect("Compare with", list(everyone), default=same, format_func=everyone.get, max_selections=2, key=f"cmp_{cid}")
    group = [c] + [r.company(i) for i in chosen]
    comparison(group)


def comparison(group: list[dict[str, Any]]) -> None:
    fields = (
        ("positioning", "Positioning"),
        ("differentiation", "Differentiation"),
        ("pricing", "Pricing"),
        ("customer_segment", "Customer segment"),
        ("distribution_channels", "Distribution"),
        ("business_model", "Business model"),
        ("advantages", "Advantages"),
        ("risks", "Risks"),
    )
    ui.table(
        [""] + [g["name"] for g in group],
        [
            [f"<span class='cs-meta'>{esc(label)}</span>"]
            + [esc(str(g[key])) if g[key] else "<span class='cs-meta'>Unavailable</span>" for g in group]
            for key, label in fields
        ],
    )
    scored = [g for g in group if g["dimensions"]]
    if len(scored) > 1:
        st.markdown("**Preliminary scores by dimension**")
        charts.show(charts.dimension_comparison(scored), "cmp_chart", "Grouped bars comparing score dimensions")


def evidence_tab() -> None:
    kinds = st.multiselect("Evidence type", list(config.EVIDENCE_TYPES), format_func=config.EVIDENCE_TYPES.get, key="ev_kind")
    shown = [e for e in ledger if not kinds or e["evidence_type"] in kinds]
    x, y = st.columns(2, gap="large")
    with x:
        st.markdown("**Supports the case**")
        ui.ledger([e for e in shown if e["direction"] == "supports"], "Nothing here.")
    with y:
        st.markdown("**Challenges the case**")
        ui.ledger([e for e in shown if e["direction"] == "challenges"], "Nothing here. Look for some.")
    rest = [e for e in shown if e["direction"] == "neutral"]
    if rest:
        st.markdown("**Context and gaps**")
        ui.ledger(rest)
    with st.expander("Add evidence"):
        forms.evidence_form(r, f"ce_{cid}", company_id=cid)
    mine = {e["id"]: f"{e['ref']}: {e['claim'][:80]}" for e in ledger}
    if mine:
        with st.expander("Remove evidence"):
            gone = st.selectbox("Item", list(mine), format_func=mine.get)
            st.caption("Theses and scores that cite it will show the reference as missing.")
            if st.button("Remove from ledger"):
                r.db.delete("evidence", gone)
                r.log("Evidence", f"Removed evidence {mine[gone].split(':')[0]}", "company", cid)
                ui.flash("Evidence removed")
                st.rerun()
    sections.evidence_legend()


def notes_tab() -> None:
    result = ui.ai_button("Write a research brief with Claude", "brief", lambda: workflows.company_request(r, "company_research", cid), r)
    if result:
        ui.guarded(
            lambda: r.add_note(cid, f"Research brief, {ui.day(date.today().isoformat())}", workflows.brief_as_text(result.output), "ai"),
            "Brief saved as a note",
        )
    with st.form("note", clear_on_submit=True):
        title, text = st.text_input("Title"), st.text_area("Note", height=110)
        if st.form_submit_button("Add note"):
            ui.guarded(lambda: r.add_note(cid, title, text), "Note added")
    notes = r.notes(cid)
    if not notes:
        ui.empty("No notes yet.")
    for n in notes:
        with st.container(border=True):
            ui.h(f'<div class="cs-title">{esc(n["title"])}</div><div class="cs-body" style="white-space:pre-wrap">{esc(n["body"])}</div>')
            ui.provenance(n["origin"], n["created_at"])
            if st.button("Delete note", key=f"nd_{n['id']}", type="tertiary"):
                r.db.delete("research_notes", n["id"])
                st.rerun()


def edit_tab() -> None:
    st.download_button("Export this company (CSV)", exports.companies_csv(r, [cid]), f"{exports.file_slug(c['name'])}.csv", "text/csv")
    values = forms.company_form(f"edit_{cid}", c)
    if values is not None:
        ui.guarded(lambda: r.update_company(cid, CompanyIn(**values)), "Company saved")
    with st.popover("Delete company"):
        st.write("This also deletes its evidence, scores, theses, scenarios, pipeline entry and interactions.")
        if st.button("Delete permanently", type="primary"):
            r.delete_company(cid)
            st.session_state.pop("company_id", None)
            ui.flash("Company deleted")
            st.rerun()


tabs = {
    "Profile": profile_tab,
    "Business model": model_tab,
    "Unit economics": economics_tab,
    "Competition": compare_tab,
    f"Evidence ({len(ledger)})": evidence_tab,
    "Notes": notes_tab,
    "Edit": edit_tab,
}
for tab, render in zip(st.tabs(list(tabs)), tabs.values(), strict=True):
    with tab:
        render()
