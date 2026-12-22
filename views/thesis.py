from __future__ import annotations

import copy

import streamlit as st

from scout import config, exports, workflows
from scout.ai.schemas import THESIS_SECTIONS
from scout.ui import components as ui
from scout.ui import sections

r = ui.repo()
ui.header("Investment Thesis", "Build the case, then let a sceptic take it apart. Conclusions are preliminary, never advice.")

current = r.current_theses()
if current and st.session_state.get("company_id") is None:
    st.session_state["company_id"] = current[0]["company_id"]
if current:
    with st.container(horizontal=True, gap="small"):
        st.html('<div class="cs-meta">Theses on file:</div>', width="content")
        for t in current:
            ui.link(t["company_name"], "thesis", f"tj_{t['id']}", company_id=t["company_id"])

c = ui.company_picker(r)
if not c:
    st.stop()
cid = c["id"]
versions = r.theses(cid)

if not versions:
    st.header(c["name"])
    ui.empty(
        "No thesis yet. Claude can write one from the evidence ledger, or you can start from a draft that only arranges stored records."
    )
    count = len(r.evidence(cid))
    st.caption(f"{count} evidence items on record." + (" Add more evidence first for a useful result." if count < 4 else ""))
    extra = st.text_input("Direction for the analysis (optional)", max_chars=400, key="th_extra") if not ui.ai_blocker() else ""
    result = ui.ai_button(
        "Generate thesis with Claude", "th_new", lambda: workflows.company_request(r, "thesis", cid, extra), r, primary=True
    )
    if result:
        ui.guarded(lambda: workflows.save_thesis(r, cid, result.output), "Thesis saved")
    if st.button("Create a working draft without AI"):
        ui.guarded(lambda: r.save_thesis(cid, *workflows.template_thesis(r, cid), "template"), "Working draft created")
    st.stop()

labels = {t["id"]: f"Version {t['version']}, {ui.ORIGIN.get(t['origin'], t['origin'])}, {ui.day(t['created_at'])}" for t in versions}
a, b = st.columns([3, 2], vertical_alignment="bottom")
with a:
    st.header(c["name"])
picked = b.selectbox("Version", list(labels), format_func=labels.get, key=f"ver_{cid}_{len(versions)}")
thesis = next(t for t in versions if t["id"] == picked)
sections.conclusion_block(thesis)
ui.provenance(thesis["origin"], thesis["created_at"])
if thesis["origin"] == "template":
    ui.note("This draft arranges stored records. No analysis was performed, so the conclusion is a placeholder.")

slug = exports.file_slug(f"{c['name']}-thesis")
x, y, z, _ = st.columns([1.2, 1.2, 1.3, 2])
x.download_button("Download PDF", lambda: exports.thesis_pdf(r, thesis), f"{slug}.pdf", "application/pdf", width="stretch")
y.download_button("Download Markdown", exports.thesis_markdown(r, thesis), f"{slug}.md", "text/markdown", width="stretch")
if z.button("Company profile", width="stretch"):
    ui.go("companies", company_id=cid)

memo_tab, sceptic, founders, revise = st.tabs(["Thesis", "Challenge", "Founder questions", "Revise"])
with memo_tab:
    sections.memo(r, thesis)
    sections.evidence_legend()

with sceptic:
    challenge = r.challenge(thesis["id"])
    if challenge:
        ui.provenance(challenge["origin"], challenge["created_at"])
        sections.challenge_block(r, thesis, challenge)
    else:
        ui.empty("This version has not been challenged yet.")
    result = ui.ai_button(
        "Challenge again with Claude" if challenge else "Challenge this thesis with Claude",
        "ch",
        lambda: workflows.challenge_request(r, thesis),
        r,
        fresh=bool(challenge),
        primary=not challenge,
    )
    if result:
        ui.guarded(lambda: r.save_challenge(thesis["id"], result.output, "ai"), "Challenge saved")
    if not challenge and ui.ai_blocker():
        st.markdown("**Questions to ask yourself meanwhile**")
        ui.bullets(workflows.STANDARD_CHECKS)

with founders:
    questions = (thesis["content"].get("diligence_questions") or {}).get("claims") or []
    st.markdown("**From this thesis**")
    ui.claims(questions, ui.ref_index(r.evidence()))
    result = ui.ai_button("Prepare founder questions with Claude", "fq", lambda: workflows.company_request(r, "founder_questions", cid), r)
    if result:
        st.session_state[f"fq_{cid}"] = result.output
    out = st.session_state.get(f"fq_{cid}")
    if out:
        st.markdown("**Research before the meeting**")
        ui.bullets(out["checklist"])
        ui.table(
            ["Theme", "Question", "Why ask", "A strong answer"],
            [[ui.esc(q[k]) for k in ("theme", "question", "why_ask", "strong_answer")] for q in out["questions"]],
        )
        if st.button("Save to company notes"):
            ui.guarded(lambda: r.add_note(cid, "Founder questions", workflows.questions_as_text(out), "ai"), "Saved to notes")

with revise:
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Edit by hand**")
        key = st.selectbox("Section", list(THESIS_SECTIONS), format_func=THESIS_SECTIONS.get)
        section = thesis["content"].get(key) or {"narrative": "", "claims": []}
        with st.form(f"edit_{thesis['id']}_{key}"):
            narrative = st.text_area("Section text", section["narrative"], height=150)
            conclusion = st.selectbox("Conclusion", config.CONCLUSIONS, index=config.CONCLUSIONS.index(thesis["conclusion"]))
            rationale = st.text_area("Reason for the conclusion", thesis["conclusion_rationale"] or "", height=100)
            st.caption("Saving creates a new version. Earlier versions stay available.")
            if st.form_submit_button("Save new version", type="primary"):
                content = copy.deepcopy(thesis["content"])
                content[key] = {**section, "narrative": narrative.strip()}
                ui.guarded(lambda: r.save_thesis(cid, conclusion, rationale.strip(), content, "user"), "New version saved")
        with st.popover("Delete this version"):
            if st.button("Delete permanently", type="primary"):
                r.db.delete("theses", thesis["id"])
                r.log("Thesis", f"Deleted thesis v{thesis['version']} for {c['name']}", "company", cid)
                ui.flash("Version deleted")
                st.rerun()
    with right:
        st.markdown("**Revise with Claude**")
        st.caption("Uses the current ledger, this version and the latest challenge. Saves a new version.")
        extra = st.text_area(
            "What should change?",
            max_chars=800,
            height=110,
            key="rev_extra",
            placeholder="For example: answer the retention challenge and be stricter on market size",
        )

        result = ui.ai_button(
            "Regenerate thesis", "th_rev", lambda: workflows.revision_request(r, thesis, extra), r, fresh=True, primary=True
        )
        if result:
            ui.guarded(lambda: workflows.save_thesis(r, cid, result.output), "New version saved")
        if st.button("Rebuild the working draft without AI"):
            ui.guarded(lambda: r.save_thesis(cid, *workflows.template_thesis(r, cid), "template"), "Working draft created")
