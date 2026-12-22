"""Forms shared between pages."""

from __future__ import annotations

from typing import Any

import streamlit as st

from .. import config, scoring
from ..models import EvidenceIn, SourceIn
from ..repository import Repository
from . import components as ui


def company_form(key: str, c: dict[str, Any] | None) -> dict[str, Any] | None:
    """Create or edit a company. Returns raw values on submit; validation happens in CompanyIn."""
    c = c or {}
    v: dict[str, Any] = {}

    def text(where: Any, name: str, label: str, area: bool = False, **kw: Any) -> None:
        value = c.get(name) or ""
        v[name] = where.text_area(label, value, height=80, **kw) if area else where.text_input(label, value, **kw)

    def pick(where: Any, name: str, label: str, options: list[str]) -> None:
        v[name] = where.selectbox(label, options, index=options.index(c[name]) if c.get(name) in options else 0)

    with st.form(key):
        text(st, "name", "Company name *")
        a, b = st.columns(2)
        text(a, "website", "Website", placeholder="https://")
        pick(b, "category", "Category *", config.CATEGORIES)
        text(st, "description", "What it does", area=True)
        a, b = st.columns(2)
        text(a, "subcategory", "Focus")
        text(b, "geography", "Location")
        v["founding_year"] = a.number_input("Founding year", 1850, None, c.get("founding_year"), step=1)
        pick(b, "funding_stage", "Funding stage", config.FUNDING_STAGES)
        text(a, "business_model", "Business model")
        text(b, "customer_segment", "Customer segment")
        text(a, "product_offering", "Products")
        text(b, "distribution_channels", "Distribution")
        text(a, "known_investors", "Known investors")
        text(b, "competitors", "Competitors")
        text(a, "funding_summary", "Funding notes")
        pick(b, "stage_fit", "Stage fit", config.STAGE_FIT)
        with st.expander("Competitive position"):
            for name, label in (
                ("positioning", "Positioning"),
                ("differentiation", "Differentiation"),
                ("pricing", "Pricing"),
                ("advantages", "Advantages"),
                ("risks", "Risks"),
            ):
                text(st, name, label, area=True)
        st.caption("Leave a field blank if you do not know it. Blank fields show as unavailable.")
        if st.form_submit_button("Save company", type="primary"):
            return v
    return None


def score_form(r: Repository, c: dict[str, Any]) -> None:
    dims = c.get("dimensions") or {}
    with st.form(f"score_form_{c['id']}", border=False):
        new: dict[str, dict[str, Any]] = {}
        for key, (name, weight, meaning) in scoring.DIMENSIONS.items():
            old = dims.get(key) or {}
            value = st.slider(f"{name} (weight {weight})", 0.0, 10.0, float(old.get("score", 5)), 0.5, help=meaning)
            reason = st.text_input(
                f"Reason for {name.lower()}", old.get("reasoning") or "", label_visibility="collapsed", placeholder="Reason"
            )
            new[key] = {"score": value, "reasoning": reason.strip(), "evidence_refs": old.get("evidence_refs") or []}
        missing = st.text_area("Missing information, one item per line", "\n".join(c.get("missing_information") or []), height=100)
        why = st.text_input("Why are you changing it?", max_chars=300)
        if st.form_submit_button("Save score", type="primary"):
            gaps = [m.strip() for m in missing.splitlines() if m.strip()]
            ui.guarded(lambda: r.save_score(c["id"], new, gaps, "user", why.strip()), "Score saved")


def evidence_form(r: Repository, key: str, company_id: int | None = None, trend_id: int | None = None) -> None:
    with st.form(key, clear_on_submit=False):
        claim = st.text_area("What do you know? *", height=80)
        a, b = st.columns(2)
        kinds = list(config.EVIDENCE_TYPES)
        kind = a.selectbox("Evidence type", kinds, index=1, format_func=config.EVIDENCE_TYPES.get)
        direction = b.selectbox("Direction", ["supports", "challenges", "neutral"], format_func=str.capitalize)
        st.caption("A verified fact or source-supported observation needs a source.")
        title = st.text_input("Source title")
        a, b = st.columns(2)
        publisher = a.text_input("Publisher")
        published = b.date_input("Publication date", value=None, format="DD/MM/YYYY")
        url = st.text_input("Source link", placeholder="https://")
        if st.form_submit_button("Add to ledger", type="primary"):

            def save() -> int:
                source = (
                    SourceIn(title=title, publisher=publisher, url=url, published_date=published)
                    if title.strip() or publisher.strip() or url.strip()
                    else None
                )
                return r.add_evidence(EvidenceIn(claim=claim, evidence_type=kind, direction=direction, source=source), company_id, trend_id)

            ui.guarded(save, "Evidence added")
