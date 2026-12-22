"""Builds the smallest useful research file for each AI call."""

from __future__ import annotations

import json
from typing import Any

from .. import config, scoring
from ..repository import Repository

COMPANY_FIELDS = (
    "name",
    "description",
    "category",
    "subcategory",
    "geography",
    "founding_year",
    "business_model",
    "customer_segment",
    "product_offering",
    "distribution_channels",
    "funding_stage",
    "funding_summary",
    "known_investors",
    "competitors",
    "positioning",
    "differentiation",
    "pricing",
    "advantages",
    "risks",
)
BRIEF_FIELDS = ("name", "description", "category", "subcategory", "business_model", "customer_segment", "geography")


def _dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1)


def ledger(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "ref": e["ref"],
            "type": e["evidence_type"],
            "direction": e["direction"],
            "claim": e["claim"],
            "source": e["publisher"],
            "date": e["published_date"],
        }
        for e in items
    ]


def company_file(repo: Repository, company_id: int, with_analysis: bool = False) -> tuple[dict[str, Any], dict[str, str]]:
    company = repo.company(company_id) or {}
    evidence = repo.evidence(company_id)
    data: dict[str, Any] = {
        "company_id": company_id,
        "company": {k: company.get(k) or "unavailable" for k in COMPANY_FIELDS},
        "founders": [{"name": f["name"], "role": f["role"], "background": f["background"]} for f in repo.founders(company_id)],
        "reported_metrics_inr_crore": [{k: m[k] for k in ("period", "metric", "value_cr", "publisher")} for m in repo.metrics(company_id)],
        "evidence_ledger": ledger(evidence),
    }
    if with_analysis:
        data["business_analysis"] = company.get("business_analysis") or "unavailable"
        if company.get("dimensions"):
            data["current_score"] = {
                "overall": company["overall"],
                "confidence": company["confidence"],
                "missing": company["missing_information"],
            }
    return data, {e["ref"]: e["evidence_type"] for e in evidence}


def candidates_file(repo: Repository, companies: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str], set[int]]:
    out: list[dict[str, Any]] = []
    refs: dict[str, str] = {}
    for c in companies:
        items = repo.evidence(c["id"])
        refs |= {e["ref"]: e["evidence_type"] for e in items}
        out.append({"company_id": c["id"], **{k: c.get(k) for k in BRIEF_FIELDS}, "evidence_ledger": ledger(items)})
    return out, refs, {c["id"] for c in companies}


def scoring_guide() -> dict[str, Any]:
    return {
        k: {"label": label, "weight": weight, "high_score_means": meaning} for k, (label, weight, meaning) in scoring.DIMENSIONS.items()
    }


def signal_file(repo: Repository, signal: dict[str, Any]) -> tuple[str, set[int]]:
    trends = repo.trends()
    return _dump(
        {
            "signal": {k: signal.get(k) for k in ("headline", "summary", "publisher", "published_date")},
            "categories": config.CATEGORIES,
            "existing_trends": [{"id": t["id"], "name": t["name"], "behaviour": t["behaviour_change"]} for t in trends],
        }
    ), {t["id"] for t in trends}


def trend_signals_file(repo: Repository, signals: list[dict[str, Any]]) -> str:
    return _dump(
        {
            "signals": [
                {"id": s["id"], "headline": s["headline"], "summary": s["summary"], "date": s["published_date"], "category": s["category"]}
                for s in signals
            ],
            "existing_trends": [t["name"] for t in repo.trends()],
            "categories": config.TREND_CATEGORIES,
        }
    )


dump = _dump
