from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from scout import config, exports, scoring, workflows
from scout.ingestion import FEEDS, RSSSource, ingest
from scout.models import CompanyIn, SignalIn
from scout.ui import charts, forms, sections
from scout.ui import components as ui
from scout.ui.components import esc

r = ui.repo()
ui.header("Opportunity Radar", "Find companies and consumer signals, and see exactly why each one scores the way it does.")

VIEWS = ["Companies", "Signals", "Reported economics", "Add", "How scoring works"]
wanted = st.session_state.pop("radar_tab", None)
if wanted in VIEWS:
    st.session_state["radar_view"] = wanted
elif "radar_view" not in st.session_state:
    st.session_state["radar_view"] = st.session_state.get("_radar_last", VIEWS[0])
view = st.segmented_control("View", VIEWS, key="radar_view", label_visibility="collapsed", required=True)
st.session_state["_radar_last"] = view


def score_panel(c: dict[str, Any]) -> None:
    st.divider()
    top, action = st.columns([4, 1], vertical_alignment="center")
    top.subheader(c["name"])
    with action:
        if st.button("Open company profile", width="stretch"):
            ui.go("companies", company_id=c["id"])
    if not c["dimensions"]:
        ui.empty("This company has no score yet. Set one below, or ask Claude for a first pass.")
    else:
        band, meaning = scoring.band(c["overall"])
        left, right = st.columns([3, 2], gap="large")
        with left:
            ui.h(
                f'<div class="cs-kpi"><b>{c["overall"]:.1f} / 100</b><span>Preliminary analytical assessment. '
                f"{esc(band)}: {esc(meaning)}</span></div>"
            )
            ui.tags(f"{c['confidence']} confidence", c["stage_fit"], c["pipeline_stage"])
            ui.provenance(c["score_origin"])
        with right:
            ui.label("Missing information")
            ui.bullets(c["missing_information"], "No gaps listed.")
        ui.score_table(c["dimensions"], ui.ref_index(r.evidence()))
    a, b = st.columns(2)
    with a.expander("Adjust the score by hand"):
        forms.score_form(r, c)
    with b.expander("Score history"):
        for s in r.score_history(c["id"]):
            ui.h(
                f'<div class="cs-body"><b>{s["overall"]:.1f}</b> {esc(s["confidence"])} confidence. '
                f'<span class="cs-meta">{esc(ui.ORIGIN.get(s["origin"], ""))}, {ui.day(s["created_at"])}. '
                f"{esc(s['note'] or '')}</span></div>"
            )
    result = ui.ai_button("Score again with Claude", f"score_{c['id']}", lambda: workflows.company_request(r, "scoring", c["id"]), r)
    if result:
        ui.guarded(lambda: workflows.save_score(r, c["id"], result.output), "New score saved")


def companies_view() -> None:
    preset = st.session_state.pop("radar_min", None)
    if preset is not None:
        st.session_state["f_min"] = preset
        st.session_state["f_fit"] = config.STAGE_FIT[:2]
    a, b, c = st.columns([2, 2, 2])
    search = a.text_input("Search", placeholder="Name, product, founder, investor", key="f_search")
    cats = b.multiselect("Category", config.CATEGORIES, key="f_cat")
    fits = c.multiselect("Stage fit", config.STAGE_FIT, key="f_fit")
    d, e, f, g = st.columns([2, 2, 2, 2])
    stages = d.multiselect("Funding stage", config.FUNDING_STAGES, key="f_stage")
    places = sorted({x["geography"] for x in r.companies() if x["geography"]})
    geos = e.multiselect("Location", places, key="f_geo")
    minimum = f.slider("Minimum score", 0, 100, step=5, key="f_min")
    sort = g.selectbox("Sort by", ["Score", "Name", "Founding year", "Recently updated"], key="f_sort")
    rows = r.companies(search, cats, stages, geos, fits, minimum, sort)
    if not rows:
        ui.empty("No company matches these filters. Clear one, or add a company in the Add view.")
        return
    frame = pd.DataFrame(
        [
            {
                "Company": x["name"],
                "Category": x["category"],
                "Focus": x["subcategory"],
                "Stage": x["funding_stage"],
                "Fit": x["stage_fit"],
                "Score": x["overall"],
                "Confidence": x["confidence"],
                "Pipeline": x["pipeline_stage"] or "Not added",
                "Location": x["geography"],
            }
            for x in rows
        ]
    )
    st.caption(f"{len(rows)} of {r.kpis()['companies']} companies. Select a row to see its score in detail.")
    event = st.dataframe(
        frame,
        hide_index=True,
        width="stretch",
        height=min(38 + 35 * len(rows), 520),
        on_select="rerun",
        selection_mode="single-row",
        key="radar_table",
        column_config={
            "Score": st.column_config.ProgressColumn("Preliminary score", min_value=0, max_value=100, format="%.1f"),
            "Company": st.column_config.TextColumn(width="medium"),
        },
    )
    ids = [x["id"] for x in rows]
    x, y, _ = st.columns([1, 1, 4])
    x.download_button(
        "Export radar (CSV)", exports.radar_csv(rows), f"{exports.file_slug('opportunity-radar')}.csv", "text/csv", width="stretch"
    )
    y.download_button(
        "Export companies (CSV)", exports.companies_csv(r, ids), f"{exports.file_slug('companies')}.csv", "text/csv", width="stretch"
    )
    picked = event.selection.rows
    chosen = rows[picked[0]] if picked and picked[0] < len(rows) else rows[0]
    score_panel(chosen)


def signal_card(s: dict[str, Any], opened: bool) -> None:
    with st.container(border=True):
        ui.h(
            f'<div class="cs-title">{ui.ext(s["url"], s["headline"])}</div><div class="cs-meta">{esc(s["publisher"])}. Published '
            f"{ui.day(s['published_date'])}. Retrieved {ui.day(s['retrieved_date'])}. {esc(config.ACCESS_LEVELS[s['access_level']])}.</div>"
        )
        relevance = f"Relevance {s['relevance']}/100" if s["relevance"] is not None else "Relevance not set"
        ui.h(ui.tag(s["category"]) + ui.tag(relevance, "open") + ui.tag(ui.ORIGIN.get(s["origin"], s["origin"]), "open"))
        if s["summary"]:
            ui.body(s["summary"])
        ui.h(f'<div class="cs-body"><b>Why it matters:</b> {esc(s["why_it_matters"] or "Not analysed yet.")}</div>')
        if s["trend_id"]:
            ui.link(f"Trend: {s['trend_name']}", "trends", f"st_{s['id']}", trend_id=s["trend_id"])
        with st.expander("Analyse, link or dismiss", expanded=opened):
            result = ui.ai_button("Analyse with Claude", f"sa_{s['id']}", lambda: workflows.signal_request(r, s), r)
            if result:
                st.session_state[f"sa_out_{s['id']}"] = result.output
                ui.guarded(lambda: workflows.save_signal_analysis(r, s["id"], result.output), "Signal updated")
            if out := st.session_state.get(f"sa_out_{s['id']}"):
                ui.facts(
                    [
                        ("Behaviour change", out["behaviour_change"]),
                        ("Customer", out["target_customer"]),
                        ("Problem", out["problem_solved"]),
                        ("Counter view", out["counter_view"]),
                    ]
                )
                ui.bullets(out["open_questions"])
            trends = {None: "No trend", **{t["id"]: t["name"] for t in r.trends()}}
            with st.form(f"sf_{s['id']}", border=False):
                keys = list(trends)
                trend = st.selectbox("Trend", keys, index=keys.index(s["trend_id"]) if s["trend_id"] in keys else 0, format_func=trends.get)
                why = st.text_area("Why it matters", s["why_it_matters"] or "", height=80)
                x, y, _ = st.columns([1, 1, 3])
                if x.form_submit_button("Save", type="primary", width="stretch"):
                    ui.guarded(
                        lambda: r.db.update("signals", s["id"], {"trend_id": trend, "why_it_matters": why.strip() or None}), "Signal saved"
                    )
                if y.form_submit_button("Dismiss", width="stretch"):
                    ui.guarded(lambda: r.db.update("signals", s["id"], {"status": "Dismissed"}), "Signal dismissed")
        if st.button("Develop into an opportunity", key=f"dev_{s['id']}"):
            ui.go("engine", engine_text=s["why_it_matters"] or s["summary"] or s["headline"], engine_run_id=None)


def signals_view() -> None:
    target = st.session_state.pop("signal_id", None)
    a, b, c = st.columns([2, 2, 1], vertical_alignment="bottom")
    search = a.text_input("Search signals", key="sig_search")
    cats = b.multiselect("Category", config.CATEGORIES, key="sig_cat")
    if c.button("Refresh public feeds", width="stretch", help="Reads the RSS feeds of " + ", ".join(f["name"] for f in FEEDS)):
        with st.spinner("Reading public feeds"):
            report = ingest(r, [RSSSource(f["name"], f["url"]) for f in FEEDS])
        ui.flash(f"{report.added} new, {report.duplicates} already stored, {report.filtered} not relevant")
        for error in report.errors:
            ui.flash(error, ":material/warning:")
        st.rerun()
    rows = r.signals(search, cats)
    if target:
        rows.sort(key=lambda s: s["id"] != target)
    if not rows:
        ui.empty("No signals match. Clear the filters, refresh the feeds or add one by hand.")
        return
    x, y = st.columns([5, 1], vertical_alignment="center")
    x.caption(f"{len(rows)} signals, newest first." + (" The signal you opened is at the top." if target else ""))
    y.download_button("Export (CSV)", exports.signals_csv(r), f"{exports.file_slug('signals')}.csv", "text/csv", width="stretch")
    limit = st.session_state.get("sig_limit", 10)
    for s in rows[:limit]:
        signal_card(s, s["id"] == target)
    if len(rows) > limit and st.button("Show more signals"):
        st.session_state["sig_limit"] = limit + 10
        st.rerun()


def economics_view() -> None:
    st.subheader("Who can afford their marketing?")
    ui.body(
        "Each point uses filed accounts as reported by the linked press. Companies to the right keep more revenue after "
        "materials. Companies higher up spend more of it on marketing. Above the dotted line, marketing alone is larger "
        "than everything left after materials."
    )
    points = charts.economics_points(r.metrics())
    if not points:
        ui.empty("No company has revenue, materials and marketing cost recorded for the same year.")
        return
    charts.show(charts.economics_map(points), "eco_map", "Scatter of materials margin against marketing share of revenue")
    st.caption(
        "Materials margin is a proxy for gross margin. It leaves out packaging, freight and manufacturing labour where "
        "these are reported elsewhere, so treat it as an upper limit. Years differ between companies."
    )
    ui.table(
        ["Company", "Year", "Revenue, Rs crore", "After materials", "Marketing share", "Source"],
        [
            [
                esc(p["name"]),
                esc(p["period"]),
                f"{p['revenue']:,.0f}",
                f"{p['materials_margin']:.0f}%",
                f"{p['marketing_share']:.0f}%",
                ui.ext(p["url"], p["publisher"]),
            ]
            for p in points
        ],
        {2, 3, 4},
    )


def add_view() -> None:
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Add a company")
        values = forms.company_form("new_company", None)
        if values is not None:

            def save() -> None:
                cid = r.add_company(CompanyIn(**values))
                st.session_state["company_id"] = cid

            before = st.session_state.get("company_id")
            if ui.guarded(save, rerun=False) is None and st.session_state.get("company_id") != before:
                ui.flash("Company added")
                ui.go("companies")
    with right:
        st.subheader("Add a consumer signal")
        with st.form("new_signal"):
            title = st.text_input("Headline *")
            a, b = st.columns(2)
            publisher = a.text_input("Source *")
            published = b.date_input("Publication date", value=None, format="DD/MM/YYYY")
            url = st.text_input("Link *", placeholder="https://")
            category = st.selectbox("Category *", config.CATEGORIES)
            summary = st.text_area("Summary in your own words", height=80)
            why = st.text_area("Why it matters", height=80)
            trends = {None: "No trend", **{t["id"]: t["name"] for t in r.trends()}}
            trend = st.selectbox("Trend", list(trends), format_func=trends.get)
            if st.form_submit_button("Add signal", type="primary"):
                ui.guarded(
                    lambda: r.add_signal(
                        SignalIn(
                            title=title,
                            publisher=publisher,
                            url=url,
                            published_date=published,
                            category=category,
                            summary=summary,
                            why_it_matters=why,
                            trend_id=trend,
                        )
                    ),
                    "Signal added",
                )
        st.caption("Paste links to public pages only. The app stores the link and your notes, not the article.")


def method_view() -> None:
    st.subheader("How the score is built")
    ui.body(
        "Seven dimensions are each scored from 0 to 10, multiplied by a fixed weight and added to give a total out of 100. "
        "A score is a preliminary analytical assessment. It helps decide where to spend time; it is not a fact or a rating."
    )
    ui.table(
        ["Dimension", "Weight", "What a high score needs"],
        [[f"<b>{esc(a)}</b>", str(w), esc(t)] for a, w, t in scoring.DIMENSIONS.values()],
        {1},
    )
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("**Reading the total**")
        ui.table(["From", "Band", "Meaning"], [[str(f), f"<b>{esc(n)}</b>", esc(m)] for f, n, m in scoring.BANDS], {0})
    with b:
        st.markdown("**Confidence is separate**")
        ui.bullets(
            [
                "High: at least 4 sourced items, 2 of them verified facts, and no more than 3 listed gaps.",
                "Medium: at least 3 sourced items, or 1 verified fact plus another sourced item.",
                "Low: anything less.",
                "Confidence is calculated from the evidence ledger, so a persuasive story cannot raise it.",
            ]
        )
    sections.evidence_legend()


{
    "Companies": companies_view,
    "Signals": signals_view,
    "Reported economics": economics_view,
    "Add": add_view,
    "How scoring works": method_view,
}[view or VIEWS[0]]()
