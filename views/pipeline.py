from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from scout import config, exports
from scout.models import InteractionIn, PipelineIn
from scout.ui import components as ui
from scout.ui.components import esc

r = ui.repo()
ui.header("Founder Pipeline", "Where each company stands and what happens next.")
rows = r.pipeline()
BOARD, CLOSED = config.PIPELINE_STAGES[:7], config.PIPELINE_STAGES[7:]


def as_date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


@st.dialog("Pipeline record", width="large")
def record(company_id: int) -> None:
    p = next((x for x in r.pipeline() if x["company_id"] == company_id), None)
    if not p:
        ui.empty("This company is no longer in the pipeline.")
        return
    st.subheader(p["name"])
    ui.h(f'<div class="cs-meta">{esc(p["category"])}. Founders: {esc(p["founders"] or "unavailable")}</div>')
    details, talks = st.tabs(["Details", f"Interactions ({p['interaction_count']})"])
    with details, st.form(f"pf_{company_id}", border=False):
        a, b, c = st.columns(3)
        stage = a.selectbox("Stage", config.PIPELINE_STAGES, index=config.PIPELINE_STAGES.index(p["stage"]))
        priority = b.selectbox("Priority", config.PRIORITIES, index=config.PRIORITIES.index(p["priority"]))
        status = c.selectbox("Research status", config.RESEARCH_STATUS, index=config.RESEARCH_STATUS.index(p["research_status"]))
        next_step = st.text_input("Next step", p["next_step"] or "")
        a, b = st.columns(2)
        follow = a.date_input("Follow up on", as_date(p["follow_up_date"]), format="DD/MM/YYYY")
        meeting = b.date_input("Meeting date", as_date(p["meeting_date"]), format="DD/MM/YYYY")
        notes = st.text_area("Notes", p["notes"] or "", height=90)
        if st.form_submit_button("Save", type="primary"):
            ui.guarded(
                lambda: r.save_pipeline(
                    company_id,
                    PipelineIn(
                        stage=stage,
                        priority=priority,
                        research_status=status,
                        next_step=next_step,
                        follow_up_date=follow,
                        meeting_date=meeting,
                        notes=notes,
                    ),
                ),
                "Pipeline updated",
            )
    with talks:
        items = r.interactions(company_id)
        if not items:
            ui.empty("No interactions logged. Record only contact that has taken place.")
        for i in items:
            who = f" with {i['founder_name']}" if i["founder_name"] else ""
            ui.h(
                f'<div class="cs-title">{esc(i["kind"])}{esc(who)}, {ui.day(i["occurred_on"])}</div>'
                f'<div class="cs-body">{esc(i["summary"])}</div>'
            )
        with st.form(f"int_{company_id}"):
            a, b, c = st.columns(3)
            kind = a.selectbox("Type", config.INTERACTION_KINDS)
            when = b.date_input("Date", date.today(), max_value=date.today(), format="DD/MM/YYYY")
            people = {None: "Not specified", **{f["id"]: f["name"] for f in r.founders(company_id)}}
            founder = c.selectbox("Founder", list(people), format_func=people.get)
            summary = st.text_area("What was discussed?", height=80)
            if st.form_submit_button("Log interaction"):
                ui.guarded(
                    lambda: r.add_interaction(company_id, InteractionIn(kind=kind, occurred_on=when, summary=summary, founder_id=founder)),
                    "Interaction logged",
                )
    a, b = st.columns(2)
    if a.button("Open company research", width="stretch"):
        ui.go("companies", company_id=company_id)
    if b.button("Remove from pipeline", width="stretch"):
        r.remove_from_pipeline(company_id)
        ui.flash("Removed from the pipeline")
        st.rerun()


def add_form() -> None:
    inside = {p["company_id"] for p in rows}
    free = {c["id"]: c["name"] for c in r.companies(sort="Name") if c["id"] not in inside}
    if not free:
        ui.empty("Every tracked company is already in the pipeline. Add a new company in Opportunity Radar.")
        return
    with st.form("add_pipe", border=False):
        company = st.selectbox("Company", list(free), format_func=free.get)
        a, b = st.columns(2)
        stage = a.selectbox("Stage", config.PIPELINE_STAGES)
        priority = b.selectbox("Priority", config.PRIORITIES, index=1)
        step = st.text_input("Next step")
        if st.form_submit_button("Add to pipeline", type="primary"):
            ui.guarded(
                lambda: r.save_pipeline(company, PipelineIn(stage=stage, priority=priority, next_step=step)), "Added to the pipeline"
            )


def card(p: dict[str, Any]) -> None:
    with st.container(border=True):
        if st.button(ui.plain(p["name"]), key=f"card_{p['company_id']}", type="tertiary"):
            record(p["company_id"])
        tone = {"High": "good", "Medium": "", "Low": "open"}[p["priority"]]
        score = "" if p["overall"] is None else f"{p['overall']:.1f}/100"
        ui.h(
            f'{ui.tag(p["priority"] + " priority", tone)}<div class="cs-meta">{score}</div>'
            f'<div class="cs-body" style="font-size:.83rem">{esc(p["next_step"] or "No next step")}</div>'
        )
        due = as_date(p["follow_up_date"])
        if due:
            late = " (overdue)" if due < date.today() and p["stage"] in config.ACTIVE_STAGES else ""
            ui.h(f'<div class="cs-meta">Follow up {ui.day(p["follow_up_date"])}{late}</div>')
        if p["meeting_date"]:
            ui.h(f'<div class="cs-meta">Meeting {ui.day(p["meeting_date"])}</div>')


a, b, c = st.columns([3, 1, 1], vertical_alignment="center")
view = a.segmented_control(
    "View", ["Board", "Table", "Activity log"], default="Board", key="pipe_view", label_visibility="collapsed", required=True
)
with b.popover("Add a company", width="stretch"):
    add_form()
c.download_button("Export (CSV)", exports.pipeline_csv(r), f"{exports.file_slug('pipeline')}.csv", "text/csv", width="stretch")

if view == "Activity log":
    kinds = sorted({x["kind"] for x in r.activity(500)})
    pick = st.multiselect("Type", kinds)
    items = [x for x in r.activity(500) if not pick or x["kind"] in pick]
    ui.table(
        ["When (UTC)", "Type", "What happened"],
        [[esc(x["created_at"][:16].replace("T", " ")), esc(x["kind"]), esc(x["message"])] for x in items],
    )
elif not rows:
    ui.empty("The pipeline is empty. Add a company to begin.")
elif view == "Table":
    st.caption("Edit cells directly, then save.")
    frame = pd.DataFrame(
        [
            {
                "id": p["company_id"],
                "Company": p["name"],
                "Stage": p["stage"],
                "Priority": p["priority"],
                "Research": p["research_status"],
                "Next step": p["next_step"],
                "Follow up": as_date(p["follow_up_date"]),
                "Meeting": as_date(p["meeting_date"]),
                "Score": p["overall"],
                "Interactions": p["interaction_count"],
                "Founders": p["founders"],
            }
            for p in rows
        ]
    ).set_index("id")
    cc = st.column_config
    edited = st.data_editor(
        frame,
        hide_index=True,
        width="stretch",
        key=f"pipe_edit_{len(rows)}",
        disabled=["Company", "Score", "Interactions", "Founders"],
        column_config={
            "Stage": cc.SelectboxColumn(options=config.PIPELINE_STAGES, required=True),
            "Priority": cc.SelectboxColumn(options=config.PRIORITIES, required=True),
            "Research": cc.SelectboxColumn(options=config.RESEARCH_STATUS, required=True),
            "Next step": cc.TextColumn(width="large"),
            "Follow up": cc.DateColumn(format="DD/MM/YYYY"),
            "Meeting": cc.DateColumn(format="DD/MM/YYYY"),
            "Score": cc.NumberColumn(format="%.1f"),
        },
    )
    if st.button("Save changes", type="primary"):

        def clean(value: Any) -> Any:
            if value is None or pd.isna(value):
                return None
            return value.date() if hasattr(value, "date") else value

        def save_all() -> None:
            by_id = {p["company_id"]: p for p in rows}
            for company_id, row in edited.iterrows():
                old = by_id[company_id]
                new = PipelineIn(
                    stage=row["Stage"],
                    priority=row["Priority"],
                    research_status=row["Research"],
                    next_step=clean(row["Next step"]),
                    follow_up_date=clean(row["Follow up"]),
                    meeting_date=clean(row["Meeting"]),
                    notes=old["notes"],
                )
                if any(v != old[k] for k, v in new.model_dump(mode="json").items()):
                    r.save_pipeline(int(company_id), new)

        ui.guarded(save_all, "Pipeline saved")
else:
    st.caption("Select a company to change its stage, log an interaction or set a follow-up.")
    with st.container(key="board"):
        for col, stage in zip(st.columns(len(BOARD), gap="small"), BOARD, strict=True):
            with col:
                items = [p for p in rows if p["stage"] == stage]
                ui.h(f'<div class="cs-title">{esc(stage)} <span class="cs-meta">{len(items)}</span></div>')
                for p in items:
                    card(p)
    closed = [p for p in rows if p["stage"] in CLOSED]
    with st.expander(f"Passed and archived ({len(closed)})"):
        if not closed:
            st.caption("Nothing here yet.")
        for p in closed:
            card(p)
