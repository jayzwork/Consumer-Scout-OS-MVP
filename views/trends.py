from __future__ import annotations

from typing import Any

import streamlit as st

from scout import config, exports, workflows
from scout.models import TrendIn
from scout.ui import components as ui
from scout.ui import forms, sections
from scout.ui.components import esc

r = ui.repo()
ui.header("Consumer Trends", "How behaviour is changing, what supports that view, and what argues against it.")
trends = r.trends()


def trend_form(key: str, t: dict[str, Any] | None = None) -> None:
    t = t or {}
    with st.form(key):
        name = st.text_input("Trend name *", t.get("name") or "")
        a, b = st.columns(2)
        category = a.selectbox("Category *", config.TREND_CATEGORIES, index=config.TREND_CATEGORIES.index(t["category"]) if t else 0)
        momentum = b.selectbox("Momentum *", config.MOMENTUM, index=config.MOMENTUM.index(t["momentum"]) if t else 0)
        rationale = st.text_input("Why this momentum?", t.get("momentum_rationale") or "")
        change = st.text_area("Behaviour change *", t.get("behaviour_change") or "", height=80)
        drivers = st.text_area("Drivers, one per line", "\n".join(t.get("drivers") or []), height=90)
        segment = st.text_input("Target segment", t.get("segment") or "")
        market = st.text_area("Market implications", t.get("market_implications") or "", height=80)
        models = st.text_area("Potential business models, one per line", "\n".join(t.get("business_models") or []), height=90)
        invest = st.text_area("Investment implications", t.get("investment_implications") or "", height=80)
        size = st.text_input(
            "Market size",
            t.get("market_size_note") or "Reliable market size not available. Requires further research.",
            help="Give a figure only with its source.",
        )
        if st.form_submit_button("Save trend", type="primary"):

            def save() -> None:
                lines = lambda s: [x.strip() for x in s.splitlines() if x.strip()]  # noqa: E731
                st.session_state["trend_id"] = r.save_trend(
                    TrendIn(
                        name=name,
                        category=category,
                        momentum=momentum,
                        momentum_rationale=rationale,
                        behaviour_change=change,
                        drivers=lines(drivers),
                        segment=segment,
                        market_implications=market,
                        business_models=lines(models),
                        investment_implications=invest,
                        market_size_note=size,
                    ),
                    t.get("id"),
                )

            ui.guarded(save, "Trend saved")


def detail(t: dict[str, Any]) -> None:
    st.header(t["name"])
    ui.tags(t["momentum"], t["category"])
    ui.h(f'<div class="cs-meta">{esc(t["momentum_rationale"] or "No momentum rationale recorded.")}</div>')
    ui.provenance(t["origin"], t["updated_at"])
    ledger = r.evidence(trend_id=t["id"])
    companies, signals = r.trend_companies(t["id"]), r.signals(trend_id=t["id"])
    view, proof, comps, sigs, edit = st.tabs(
        ["Interpretation", f"Evidence ({len(ledger)})", f"Companies ({len(companies)})", f"Signals ({len(signals)})", "Edit"]
    )
    with view:
        st.caption("This tab is analytical interpretation. Sourced material is kept apart in Evidence.")
        ui.facts(
            [
                ("Behaviour change", t["behaviour_change"]),
                ("Target segment", t["segment"]),
                ("Market implications", t["market_implications"]),
                ("Investment implications", t["investment_implications"]),
                ("Market size", t["market_size_note"]),
            ]
        )
        a, b = st.columns(2, gap="large")
        with a:
            st.markdown("**Drivers**")
            ui.bullets(t["drivers"])
        with b:
            st.markdown("**Potential business models**")
            ui.bullets(t["business_models"])
        if st.button("Develop this into an opportunity", type="primary", key="t_engine"):
            ui.go("engine", engine_text=t["behaviour_change"], engine_run_id=None)
    with proof:
        a, b = st.columns(2, gap="large")
        with a:
            st.markdown("**Supports the trend**")
            ui.ledger([e for e in ledger if e["direction"] == "supports"], "Nothing supporting yet.")
        with b:
            st.markdown("**Challenges the trend**")
            ui.ledger([e for e in ledger if e["direction"] == "challenges"], "Nothing against it yet. Look for some.")
        rest = [e for e in ledger if e["direction"] == "neutral"]
        if rest:
            st.markdown("**Context**")
            ui.ledger(rest)
        with st.expander("Add evidence"):
            forms.evidence_form(r, f"te_{t['id']}", trend_id=t["id"])
        sections.evidence_legend()
    with comps:
        if not companies:
            ui.empty("No companies linked yet. Link one below.")
        for c in companies:
            with st.container(border=True):
                a, b = st.columns([5, 1], vertical_alignment="center")
                with a:
                    ui.link(c["name"], "companies", f"tc_{c['id']}", company_id=c["id"])
                    ui.h(f'<div class="cs-body">{esc(c["relevance"] or "No reason recorded.")}</div>')
                with b:
                    score = "Not scored" if c["overall"] is None else f"{c['overall']:.1f}/100"
                    ui.h(f'<div class="cs-meta" style="text-align:right">{score}</div>')
                    if st.button("Unlink", key=f"un_{c['id']}", type="tertiary"):
                        r.db.execute("DELETE FROM trend_companies WHERE trend_id = ? AND company_id = ?", [t["id"], c["id"]])
                        ui.flash("Company unlinked")
                        st.rerun()
        linked = {c["id"] for c in companies}
        others = {c["id"]: c["name"] for c in r.companies(sort="Name") if c["id"] not in linked}
        if others:
            with st.form(f"link_{t['id']}"):
                pick = st.selectbox("Link a company", list(others), format_func=others.get)
                reason = st.text_input("Why is it relevant?")
                if st.form_submit_button("Link company"):
                    if not reason.strip():
                        st.error("Give a reason, so the link can be judged later.")
                    else:
                        ui.guarded(lambda: r.link_company(t["id"], pick, reason), "Company linked")
        out = None
        pool = r.match_companies(f"{t['name']} {t['behaviour_change']}", 8)
        if pool:
            out = ui.ai_button(
                "Assess relevance with Claude",
                f"rel_{t['id']}",
                lambda: workflows.candidates_request(r, "relevance", t["behaviour_change"], pool),
                r,
            )
        if out:
            st.session_state[f"rel_out_{t['id']}"] = out.output["assessments"]
        for item in st.session_state.get(f"rel_out_{t['id']}", []):
            c = r.company(item["company_id"])
            if c:
                ui.h(
                    f'<div class="cs-body">{ui.tag(item["fit"])}<b>{esc(c["name"])}</b>: {esc(item["reason"])}'
                    f"{ui.refs_html(item['refs'], ui.ref_index(r.evidence(c['id'])))}</div>"
                )
                if c["id"] not in linked and st.button("Link this company", key=f"rl_{c['id']}"):
                    ui.guarded(
                        lambda c=c, item=item: r.link_company(t["id"], c["id"], f"{item['fit']}: {item['reason']}"), "Company linked"
                    )
    with sigs:
        if not signals:
            ui.empty("No signals linked. Open a signal in Opportunity Radar to link it here.")
        for s in signals:
            ui.h(
                f'<div class="cs-title">{ui.ext(s["url"], s["headline"])}</div><div class="cs-meta">{esc(s["publisher"])}, '
                f'{ui.day(s["published_date"])}</div><div class="cs-body">{esc(s["why_it_matters"] or s["summary"] or "")}</div>'
            )
            ui.link("Open signal", "radar", f"ts_{s['id']}", radar_tab="Signals", signal_id=s["id"])
    with edit:
        trend_form(f"edit_{t['id']}", t)
        with st.popover("Delete trend"):
            st.write("This removes the trend and its evidence. Companies and signals stay.")
            if st.button("Delete permanently", key=f"del_{t['id']}", type="primary"):
                r.db.delete("trends", t["id"])
                r.log("Trend", f"Deleted trend: {t['name']}")
                ui.flash("Trend deleted")
                st.rerun()


side, main = st.columns([1.15, 3], gap="large")
with side:
    names = [m for m in config.TREND_CATEGORIES if any(t["category"] == m for t in trends)]
    pick = st.multiselect("Category", names, key="trend_cats")
    shown = [t for t in trends if not pick or t["category"] in pick]
    if trends:
        st.download_button(
            "Export trends (CSV)", exports.trends_csv(r), f"{exports.file_slug('consumer-trends')}.csv", "text/csv", width="stretch"
        )
    current = st.session_state.get("trend_id")
    if current not in {t["id"] for t in shown}:
        current = shown[0]["id"] if shown else None
    for t in shown:
        with st.container(border=t["id"] == current):
            if st.button(ui.plain(t["name"]), key=f"pick_{t['id']}", type="tertiary"):
                st.session_state["trend_id"] = t["id"]
                st.rerun()
            ui.h(f'{ui.tag(t["momentum"])}<span class="cs-meta">{t["supporting"]} for, {t["challenging"]} against</span>')
with main:
    chosen = next((t for t in shown if t["id"] == current), None)
    if chosen:
        detail(chosen)
    else:
        ui.empty("No trends to show. Clear the category filter or create a trend below.")

st.divider()
a, b = st.columns(2, gap="large")
with a, st.expander("Create a trend by hand"):
    trend_form("new_trend")
with b, st.expander("Find trends in recent signals with Claude"):
    pool = r.signals(limit=40)
    st.caption(f"Sends headlines and summaries of the latest {len(pool)} signals. Nothing is saved until you accept a draft.")
    result = ui.ai_button("Identify trends", "ident", lambda: workflows.trends_request(r, pool), r) if pool else None
    if result:
        st.session_state["trend_drafts"] = result.output
    drafts = st.session_state.get("trend_drafts")
    if drafts:
        ui.note(drafts["caveat"])
        for i, d in enumerate(drafts["trends"]):
            with st.container(border=True):
                st.markdown(f"**{ui.plain(d['name'])}**")
                ui.tags(d["momentum"], d["category"])
                ui.facts(
                    [
                        ("Behaviour change", d["behaviour_change"]),
                        ("Why this momentum", d["momentum_rationale"]),
                        ("Argument against", d["challenging_view"]),
                        ("Supporting signals", str(len(set(d["supporting_signal_ids"]) & {s["id"] for s in pool}))),
                    ]
                )
                if st.button("Accept and save", key=f"acc_{i}"):

                    def accept(d: dict[str, Any] = d) -> None:
                        st.session_state["trend_id"] = workflows.save_trend_draft(r, d, {s["id"] for s in pool})

                    ui.guarded(accept, "Trend saved")
