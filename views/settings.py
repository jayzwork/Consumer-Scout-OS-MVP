from __future__ import annotations

import hmac

import streamlit as st

from scout import config, exports, scoring, seed
from scout.ai.service import MODELS, is_configured
from scout.ui import components as ui
from scout.ui import sections
from scout.ui.components import esc

r = ui.repo()
ui.header("Settings", "Claude, data, sources and the rules this workspace follows.")
ai, data, sources, about = st.tabs(["Claude", "Data", "Sources", "Method and limits"])

with ai:
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("Status")
        if is_configured():
            ui.note("An API key is configured. It is read from the server environment and never shown or stored by the app.")
            if config.ai_passcode() and not st.session_state.get("ai_unlocked"):
                with st.form("unlock"):
                    code = st.text_input("Passcode for live AI", type="password")
                    if st.form_submit_button("Unlock"):
                        tries = st.session_state.get("ai_tries", 0)
                        if tries >= 5:
                            st.error("Too many attempts in this session.")
                        elif hmac.compare_digest(code.encode(), config.ai_passcode().encode()):
                            st.session_state["ai_unlocked"] = True
                            st.rerun()
                        else:
                            st.session_state["ai_tries"] = tries + 1
                            st.error("That passcode is not correct.")
        else:
            ui.note("No API key is configured. Everything except live Claude analysis works.")
            st.markdown(
                "To switch it on, copy `.env.example` to `.env`, set `ANTHROPIC_API_KEY`, and restart the app. On Streamlit "
                "Community Cloud, add it under **App settings, Secrets**. Never paste a key into the app or commit it."
            )
        ids = list(MODELS)
        now = ui.model()
        if now not in ids:
            ids.insert(0, now)
        pick = st.selectbox("Model", ids, index=ids.index(now), format_func=lambda m: MODELS.get(m, (m,))[0])
        st.session_state["model"] = pick
        if pick in MODELS:
            st.caption(
                f"${MODELS[pick][1]:g} per million input tokens, ${MODELS[pick][2]:g} per million output tokens. "
                "Applies to this session. Set SCOUT_MODEL to change the default."
            )
        if pick == "claude-opus-5-6":
            st.caption("This model needs 30-day data retention on your Anthropic account.")
    with right:
        st.subheader("Usage")
        u = ui.service(r).usage_summary()
        ui.facts(
            [
                ("Calls made", str(u["calls"])),
                ("Not completed", str(u["failed"])),
                ("Input tokens", f"{u['input_tokens']:,}"),
                ("Output tokens", f"{u['output_tokens']:,}"),
                ("Estimated cost", f"${u['cost_usd']:.2f}"),
                ("Session limit", f"{st.session_state.get('ai_calls', 0)} of {config.ai_session_limit()} used"),
            ]
        )
        st.caption("Cost uses list prices at build time. Your Anthropic Console has the exact figure.")

with data:
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Export")
        for label, name, build in (
            ("Companies", "companies", exports.companies_csv),
            ("Trends", "consumer-trends", exports.trends_csv),
            ("Signals", "signals", exports.signals_csv),
            ("Pipeline", "pipeline", exports.pipeline_csv),
        ):
            st.download_button(f"{label} (CSV)", build(r), f"{exports.file_slug(name)}.csv", "text/csv", key=f"x_{name}")
        st.download_button(
            "Full database backup (SQLite)",
            r.db.backup_bytes,
            f"{exports.file_slug('consumer-scout-backup')}.db",
            "application/octet-stream",
        )
    with right:
        st.subheader("Restore and reset")
        if config.public_demo():
            ui.note(
                "This is a public demonstration. You are working in a private temporary copy that is deleted later. Download a backup "
                "to keep your work."
            )
        upload = st.file_uploader("Restore from a backup", type=["db"], help="Replaces everything in this workspace.")
        if upload and st.button("Replace current data with this backup", type="primary"):
            ui.guarded(lambda: r.db.restore_bytes(upload.getvalue()), "Backup restored")
        with st.popover("Reset to the seed dataset"):
            st.write("This deletes everything you have added or edited, then reloads the original research dataset.")
            if st.checkbox("I understand that my changes will be lost") and st.button("Reset now", type="primary"):
                for key in ("company_id", "trend_id", "signal_id", "engine_run_id"):
                    st.session_state.pop(key, None)
                ui.guarded(lambda: seed.reset(r.db), "Seed dataset reloaded")

with sources:
    rows = r.sources()
    st.caption(f"{len(rows)} sources. Links always point to the original publisher.")
    kinds = st.multiselect("How it was read", sorted({s["access_level"] for s in rows}), format_func=config.ACCESS_LEVELS.get)
    ui.table(
        ["Source", "Published", "Retrieved", "How it was read", "Evidence items"],
        [
            [
                f"{ui.ext(s['url'], s['title'])}<div class='cs-meta'>{esc(s['publisher'])}</div>",
                ui.day(s["published_date"], "Unavailable"),
                ui.day(s["retrieved_date"]),
                esc(config.ACCESS_LEVELS[s["access_level"]]),
                str(s["evidence_count"]),
            ]
            for s in rows
            if not kinds or s["access_level"] in kinds
        ],
        {4},
    )

with about:
    st.subheader("Rules the app follows")
    ui.bullets(
        [
            "Facts, company claims, interpretation, assumptions and unknowns are stored as different types.",
            "A sourced claim cannot be saved without a link. The database enforces this.",
            "Claude receives only the records needed for one task. References and companies it was not given are removed.",
            "Market sizes are shown only with a source. None met that bar in the seed dataset.",
            "Public feeds are read at low frequency, following robots.txt. Articles are linked, not copied.",
        ]
    )
    st.subheader("Known limits")
    ui.bullets(
        [
            "Filed figures come from press reports of filings. The filings themselves were not opened.",
            "Some sources were seen only as search summaries. The Sources tab marks them.",
            "Scores are judgements. Two careful people would score the same company differently.",
            "Keyword matching can miss relevant companies that use different words.",
        ]
    )
    st.subheader("Scoring weights")
    ui.table(["Dimension", "Weight"], [[esc(a), str(w)] for a, w, _ in scoring.DIMENSIONS.values()], {1})
    sections.evidence_legend()
    st.caption(config.SEED_DISCLAIMER)
