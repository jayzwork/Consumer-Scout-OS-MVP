"""Larger blocks used by more than one page: engine output, thesis memo, challenge and unit economics."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

import streamlit as st

from .. import config
from ..ai.schemas import THESIS_SECTIONS
from ..economics import FORMULAS, EconomicsInputs, EconomicsResult, calculate, sensitivity
from ..repository import Repository
from . import charts
from . import components as ui
from .components import esc


# -- engine -------------------------------------------------------------------------------------
def engine_companies(r: Repository, items: list[dict[str, Any]], key: str) -> None:
    index = ui.ref_index(r.evidence())
    known = {c["id"]: c for c in r.companies(company_ids=[i["company_id"] for i in items])} if items else {}
    if not known:
        ui.empty(
            "No tracked company matches this observation. That is a finding too: it may be white space, or the "
            "database may need more companies."
        )
    for item in items:
        c = known.get(item["company_id"])
        if not c:
            continue
        with st.container(border=True):
            left, right = st.columns([5, 1], vertical_alignment="center")
            with left:
                ui.link(c["name"], "companies", f"{key}_co_{c['id']}", company_id=c["id"])
                ui.h(
                    f'<div class="cs-body">{ui.tag(item["fit"])}{ui.tag(c["funding_stage"])}<br>{esc(item["reason"])}'
                    f"{ui.refs_html(item.get('refs'), index)}</div>"
                )
            with right:
                if st.button("Thesis", key=f"{key}_th_{c['id']}", width="stretch"):
                    ui.go("thesis", company_id=c["id"])


def engine_output(r: Repository, run: dict[str, Any], key: str = "eng") -> None:
    out = run["output"]
    consumer, market, thesis = out["consumer"], out["market"], out["thesis"]
    index = ui.ref_index(r.evidence())

    st.subheader("1. Understand the signal")
    ui.facts(
        [
            ("Changing behaviour", consumer["changing_behaviour"]),
            ("Target customer", consumer["target_customer"]),
            ("Problem", consumer["problem"]),
            ("Frequency", consumer["frequency"]),
            ("Adoption drivers", ", ".join(consumer["adoption_drivers"])),
        ]
    )
    st.subheader("2. Evaluate the market")
    ui.facts(
        [
            ("Structure", market["structure"]),
            ("Segments", ", ".join(market["segments"])),
            ("Existing alternatives", ", ".join(market["alternatives"])),
            ("Pricing", market["pricing_dynamics"]),
            ("Distribution", market["distribution"]),
            ("Purchase frequency", market["purchase_frequency"]),
            ("Potential margins", market["potential_margins"]),
            ("Barriers to adoption", ", ".join(market["adoption_barriers"])),
        ]
    )
    st.subheader("3. Possible business models")
    ui.table(
        ["Model", "Why it could work", "Main weakness"],
        [[f"<b>{esc(m['model'])}</b>", esc(m["logic"]), esc(m["main_weakness"])] for m in out["business_models"]],
    )
    st.subheader("4. Companies to assess")
    st.caption("Only companies already in the database are considered.")
    engine_companies(r, out["companies"], key)
    st.subheader("5. Investment thesis")
    ui.facts(
        [
            ("Core thesis", thesis["core_thesis"]),
            ("Why now", thesis["why_now"]),
            ("Consumer insight", thesis["consumer_insight"]),
            ("Market opportunity", thesis["market_opportunity"]),
            ("Business model", thesis["business_model"]),
            ("Competitive advantage", thesis["competitive_advantage"]),
            ("Scalability", thesis["scalability"]),
        ]
    )
    a, b, c = st.columns(3)
    for col, title, items in (
        (a, "Key risks", thesis["key_risks"]),
        (b, "Counterarguments", thesis["counterarguments"]),
        (c, "What would invalidate this", thesis["invalidation"]),
    ):
        with col:
            st.markdown(f"**{title}**")
            ui.bullets(items)
    if out["evidence_used"]:
        st.markdown("**Evidence used**")
        ui.claims(out["evidence_used"], index)
    st.subheader("6. Prepare founder discovery")
    a, b = st.columns(2)
    with a:
        st.markdown("**Founder research checklist**")
        ui.bullets(out["founder_checklist"])
    with b:
        st.markdown("**Questions for founders**")
        ui.bullets(out["founder_questions"])
    st.subheader("7. Validation plan")
    ui.table(
        ["Question", "Evidence needed", "How to get it", "Threshold"],
        [
            [f"<b>{esc(v['question'])}</b>", esc(v["evidence_needed"]), esc(v["how_to_get_it"]), esc(v["threshold"])]
            for v in out["validation_plan"]
        ],
    )


# -- thesis -------------------------------------------------------------------------------------
def conclusion_block(thesis: dict[str, Any]) -> None:
    ui.h(
        f'<div>{ui.tag(thesis["conclusion"])}<span class="cs-meta">Preliminary conclusion, version {thesis["version"]}'
        f'</span></div><div class="cs-body">{esc(thesis["conclusion_rationale"] or "")}</div>'
    )


def memo(r: Repository, thesis: dict[str, Any], only: list[str] | None = None) -> None:
    index = ui.ref_index(r.evidence())
    for number, (key, title) in enumerate(THESIS_SECTIONS.items(), 1):
        if only and key not in only:
            continue
        section = (thesis["content"] or {}).get(key) or {}
        st.subheader(title if only else f"{number}. {title}")
        if section.get("narrative"):
            ui.body(section["narrative"])
        ui.claims(section.get("claims") or [], index)


def challenge_block(r: Repository, thesis: dict[str, Any], challenge: dict[str, Any]) -> None:
    content = challenge["content"]
    index = ui.ref_index(r.evidence())
    st.markdown("**The sceptic's view**")
    ui.body(content["verdict"])
    ui.h(
        f'<div style="margin:.4rem 0 .6rem">{ui.tag(content["suggested_conclusion"])}<span class="cs-meta">Conclusion '
        f"the sceptic would defend. The thesis says: {esc(thesis['conclusion'])}</span></div>"
    )
    order = {"High": 0, "Medium": 1, "Low": 2}
    tone = {"High": "bad", "Medium": "warn", "Low": "open"}
    ui.table(
        ["Area", "Severity", "Challenge", "Test that would settle it"],
        [
            [
                f"<b>{esc(c['area'])}</b>",
                ui.tag(c["severity"], tone[c["severity"]]),
                esc(c["challenge"]) + ui.refs_html(c.get("refs"), index),
                esc(c["resolving_test"]),
            ]
            for c in sorted(content["challenges"], key=lambda x: order[x["severity"]])
        ],
    )
    st.markdown("**Stop if**")
    ui.bullets(content["kill_criteria"])


# -- unit economics -----------------------------------------------------------------------------
def rupees(value: float) -> str:
    """Whole rupees for large amounts; one decimal where rounding would hide a visible part of a small one."""
    size = abs(round(value, 1))
    text = f"{size:,.1f}" if size < 1000 and size % 1 else f"{size:,.0f}"
    return f"-₹{text}" if value < 0 else f"₹{text}"


def economics_result(inputs: EconomicsInputs, result: EconomicsResult) -> None:
    ratio = "n/a" if result.ltv_to_cac is None else f"{result.ltv_to_cac:.1f}×"
    payback = "Never" if result.payback_months is None else f"{result.payback_months:.1f} months"
    cells = st.columns(4)
    for col, value, text in zip(
        cells,
        (rupees(result.contribution_per_order), rupees(result.contribution_ltv), ratio, payback),
        ("Contribution per order", "Contribution LTV", "LTV:CAC (contribution)", "Payback"),
        strict=True,
    ):
        with col:
            ui.h(f'<div class="cs-kpi"><b>{value}</b><span>{text}</span></div>')
    if result.contribution_per_order <= 0:
        st.error("Each order loses money before acquisition cost, so more orders make the loss larger.")
    elif not result.pays_back_in_period:
        st.warning(f"The customer does not repay acquisition cost within {inputs.period_months} months on these assumptions.")
    ui.table(
        ["Measure", "Per customer", "What it means"],
        [
            ["Revenue LTV", rupees(result.revenue_ltv), "Total spend. Not profit, so it is never compared with CAC."],
            ["Gross profit LTV", rupees(result.gross_profit_ltv), "After product cost, before delivery and other variable cost."],
            ["Contribution profit LTV", rupees(result.contribution_ltv), "After all variable cost. Used for LTV:CAC."],
            ["Net value after CAC", rupees(result.net_value_per_customer), "Contribution LTV minus acquisition cost."],
            ["Orders per customer", f"{result.orders_per_customer:.1f}", f"Over {inputs.period_months} months."],
            [
                "Orders to pay back",
                "Never" if result.orders_to_payback is None else str(result.orders_to_payback),
                "Acquisition cost divided by contribution per order, rounded up.",
            ],
        ],
        {1},
    )


def economics_sensitivity(inputs: EconomicsInputs, result: EconomicsResult, key: str) -> None:
    if inputs.cac == 0:
        ui.empty("Enter an acquisition cost above zero to see the sensitivity table.")
        return
    cacs = [inputs.cac * f for f in (0.5, 0.75, 1, 1.5, 2)]
    orders = [max(1.0, round(result.orders_per_customer * f, 1)) for f in (0.5, 0.75, 1, 1.5, 2)]
    unique = sorted(set(orders))
    grid = sensitivity(inputs, cacs, unique)
    st.markdown("**How LTV:CAC changes**")
    st.caption("The outlined cell is the current scenario. Colour stops at 6×.")
    charts.show(
        charts.sensitivity_heatmap(grid, cacs, unique, (2, unique.index(orders[2]))),
        f"{key}_heat",
        "Heatmap of LTV to CAC by acquisition cost and orders per customer",
    )


def formulas() -> None:
    with st.expander("Formulas"):
        ui.table(["Measure", "Formula"], [[f"<b>{esc(a)}</b>", esc(b)] for a, b in FORMULAS])


def result_dict(inputs: EconomicsInputs) -> dict[str, Any]:
    return asdict(calculate(inputs))


def evidence_legend() -> None:
    with st.expander("What the evidence labels mean"):
        ui.table(["Label", "Meaning"], [[ui.evidence_tag(k), esc(v)] for k, v in config.EVIDENCE_DEFINITIONS.items()])
