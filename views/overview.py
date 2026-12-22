from __future__ import annotations

import streamlit as st

from scout import config
from scout.ui import charts
from scout.ui import components as ui
from scout.ui.components import esc

r = ui.repo()
ui.header("Overview", "What changed, what looks interesting and what needs attention next.")

k = r.kpis()
tiles = [
    ("companies", "Companies tracked", "radar", "All companies in the database."),
    ("trends", "Emerging trends", "trends", "Trends marked Emerging or Accelerating."),
    (
        "opportunities",
        "Opportunities identified",
        "radar",
        f"Score of {config.OPPORTUNITY_THRESHOLD:g} or more, leaving out companies kept only as comparables.",
    ),
    ("evaluating", "Under evaluation", "pipeline", "Pipeline stages from Initial Research to Investment Committee."),
    ("conviction", "High conviction", "thesis", "Current thesis concludes High Priority and the score is 60 or more."),
    ("new_signals", "New signals", "radar", f"Published in the last {config.RECENT_DAYS} days."),
]
for col, (key, text, page, help_text) in zip(st.columns(6, border=True), tiles, strict=True):
    with col:
        ui.h(f'<div class="cs-kpi" title="{esc(help_text, quote=True)}"><b>{k[key]}</b><span>{esc(text)}</span></div>')
        if st.button("View", key=f"kpi_{key}", type="tertiary", help=help_text):
            extra = {"radar_tab": "Signals"} if key == "new_signals" else {"radar_tab": "Companies"} if page == "radar" else {}
            if key == "opportunities":
                extra["radar_min"] = int(config.OPPORTUNITY_THRESHOLD)
            if key == "conviction":
                top = [t for t in r.current_theses() if t["conclusion"] == config.CONCLUSIONS[0]]
                extra = {"company_id": top[0]["company_id"]} if top else {}
            ui.go(page, **extra)

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("Latest consumer signals")
    signals = r.signals(limit=6)
    if not signals:
        ui.empty("No signals yet. Refresh the public feeds or add one in Opportunity Radar.")
    for s in signals:
        with st.container(border=True):
            ui.h(
                f'<div class="cs-title">{ui.ext(s["url"], s["headline"])}</div>'
                f'<div class="cs-meta">{esc(s["publisher"])}, {ui.day(s["published_date"])}. {esc(s["category"])}</div>'
                f'<div class="cs-body" style="margin-top:.25rem">{esc(s["why_it_matters"] or "Not analysed yet.")}</div>'
            )
            a, b = st.columns([3, 1])
            with a:
                if s["trend_id"]:
                    ui.link(s["trend_name"], "trends", f"sig_t_{s['id']}", trend_id=s["trend_id"])
                else:
                    ui.h('<div class="cs-meta">No trend linked</div>')
            with b:
                ui.link("Open signal", "radar", f"sig_{s['id']}", radar_tab="Signals", signal_id=s["id"])

with right:
    st.subheader("Priority watchlist")
    watch = [p for p in r.pipeline() if p["priority"] == "High" and p["stage"] in config.ACTIVE_STAGES]
    if not watch:
        ui.empty("Nothing is marked high priority. Set a priority in Founder Pipeline.")
    for p in watch:
        with st.container(border=True):
            ui.link(p["name"], "companies", f"w_{p['company_id']}", company_id=p["company_id"])
            ui.h(f'<div class="cs-meta">{esc(p["stage"])}</div><div class="cs-body">Next: {esc(p["next_step"] or "not set")}</div>')

    st.subheader("Emerging opportunities")
    st.caption("Highest preliminary scores among companies that still fit an early or growth round.")
    for c in r.companies(fits=config.STAGE_FIT[:2], min_score=config.OPPORTUNITY_THRESHOLD)[:6]:
        a, b = st.columns([3, 2], vertical_alignment="center")
        with a:
            ui.link(c["name"], "companies", f"o_{c['id']}", company_id=c["id"])
            ui.h(f'<div class="cs-meta">{esc(c["subcategory"] or c["category"])}</div>')
        b.html(
            f'<div class="cs-meta" style="text-align:right"><b style="color:#1b2430;font-size:1rem">{c["overall"]:.1f}</b>'
            f"/100<br>{esc(c['confidence'])} confidence</div>"
        )

    st.subheader("Recent research activity")
    pages = {
        "company": ("companies", "company_id"),
        "trend": ("trends", "trend_id"),
        "signal": ("radar", "signal_id"),
        "engine_run": ("engine", "engine_run_id"),
    }
    for item in r.activity(8):
        target = pages.get(item["entity_type"] or "")
        if target and item["entity_id"]:
            extra = {"radar_tab": "Signals"} if target[0] == "radar" else {}
            ui.link(item["message"], target[0], f"act_{item['id']}", **{target[1]: item["entity_id"]}, **extra)
        else:
            ui.h(f'<div class="cs-body">{esc(item["message"])}</div>')
        ui.h(f'<div class="cs-meta">{ui.day(item["created_at"])}</div>')

st.subheader("Investment themes")
trends = r.trends()
if trends:
    a, b = st.columns([3, 2], gap="large")
    with a:
        for t in trends:
            x, y = st.columns([4, 3], vertical_alignment="center")
            with x:
                ui.link(t["name"], "trends", f"t_{t['id']}", trend_id=t["id"])
            with y:
                ui.h(
                    f'{ui.tag(t["momentum"])}<span class="cs-meta">{ui.count(t["company_count"], "company")}, '
                    f"{ui.count(t['signal_count'], 'signal')}</span>"
                )
    with b:
        st.markdown("**Evidence behind each theme**")
        charts.show(charts.signals_by_trend(trends), "themes", "Supporting and challenging evidence items per trend")
else:
    ui.empty("No trends yet. Create one in Consumer Trends.")
