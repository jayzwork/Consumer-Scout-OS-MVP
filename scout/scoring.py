"""Transparent opportunity scoring. Scores are preliminary analytical assessments, not facts."""

from __future__ import annotations

from typing import Any

# key: (label, weight in points out of 100, what a high score requires)
DIMENSIONS: dict[str, tuple[str, int, str]] = {
    "consumer_relevance": (
        "Consumer relevance",
        20,
        "A frequent or emotionally important need, with behaviour already changing in observable ways.",
    ),
    "market_opportunity": (
        "Market opportunity",
        20,
        "A large existing spend pool or a credible path to creating one. No market-size figure is assumed.",
    ),
    "scalability": (
        "Business model scalability",
        15,
        "Unit economics that can improve with scale; limited dependence on capital, inventory or manual labour.",
    ),
    "differentiation": ("Differentiation", 15, "Something a well-funded incumbent could not copy within a year."),
    "growth_signals": ("Growth signals", 15, "Reported revenue growth, order growth or repeat behaviour. Filings outweigh company claims."),
    "technology_leverage": (
        "Technology leverage",
        10,
        "Technology that changes cost, speed or personalisation, rather than simply being present.",
    ),
    "evidence_quality": (
        "Evidence quality",
        5,
        "Share of the case that rests on filings and independent reporting instead of claims and inference.",
    ),
}
assert sum(w for _, w, _ in DIMENSIONS.values()) == 100

BANDS = [
    (75, "Strong", "Merits priority time if stage and price also fit."),
    (60, "Promising", "Counts as an identified opportunity. Validate the weakest dimension first."),
    (45, "Mixed", "Track. Needs new evidence before more time is spent."),
    (0, "Weak", "Low priority on current evidence."),
]


def validate_dimensions(scores: dict[str, float]) -> dict[str, float]:
    missing = set(DIMENSIONS) - set(scores)
    unknown = set(scores) - set(DIMENSIONS)
    if missing or unknown:
        raise ValueError(f"Score dimensions do not match the framework (missing={sorted(missing)}, unknown={sorted(unknown)})")
    clean: dict[str, float] = {}
    for key, value in scores.items():
        number = float(value)
        if not 0 <= number <= 10:
            raise ValueError(f"{DIMENSIONS[key][0]} must be between 0 and 10, got {number}")
        clean[key] = number
    return clean


def overall(scores: dict[str, float]) -> float:
    """Weighted total out of 100: sum of (score / 10) x weight."""
    clean = validate_dimensions(scores)
    return round(sum(clean[k] / 10 * DIMENSIONS[k][1] for k in DIMENSIONS), 1)


def contributions(scores: dict[str, float]) -> dict[str, float]:
    clean = validate_dimensions(scores)
    return {k: round(clean[k] / 10 * DIMENSIONS[k][1], 2) for k in DIMENSIONS}


def band(score: float) -> tuple[str, str]:
    for floor, label, meaning in BANDS:
        if score >= floor:
            return label, meaning
    return BANDS[-1][1], BANDS[-1][2]


def confidence(evidence: list[dict[str, Any]], missing_count: int = 0) -> str:
    """Rule-based confidence from the evidence ledger, independent of how high the score is.

    High needs at least 4 sourced items, at least 2 of them verified, and no more than 3 listed gaps.
    Medium needs at least 3 sourced items, or 1 verified item plus 1 other sourced item.
    """
    verified = sum(e["evidence_type"] == "verified_fact" for e in evidence)
    sourced = verified + sum(e["evidence_type"] == "source_supported" for e in evidence)
    if sourced >= 4 and verified >= 2 and missing_count <= 3:
        return "High"
    if sourced >= 3 or (verified >= 1 and sourced >= 2):
        return "Medium"
    return "Low"
