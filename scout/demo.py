"""Data for the guided demo. Reads stored records only, so it never needs a network call."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .repository import Repository

STEPS = [
    ("A consumer signal", "Three dated reports point the same way: protein is becoming an everyday purchase."),
    ("The trend behind it", "Signals become a trend only when the evidence against it is on the table too."),
    ("Companies worth a look", "The engine matches the observation to companies already in the database."),
    ("Three companies compared", "A frozen-meal brand, a scaled snack brand and an early drinks brand."),
    ("How the business works", "Protein Pantry's business model, area by area, with evidence labels."),
    ("Consumer economics", "What must be true for one customer to be worth acquiring."),
    ("Opportunity score", "Seven weighted dimensions. The score shows its reasoning and its gaps."),
    ("Investment thesis", "The case in brief. The full memo has sixteen sections."),
    ("The bear case", "A sceptical committee member responds."),
    ("Founder questions", "What to ask, and the evidence that would change our mind."),
    ("Into the pipeline", "The research ends with a decision about the next step."),
]
FOCUS, COMPARE, TREND = "protein-pantry", ("protein-pantry", "the-whole-truth", "phab"), "everyday-protein"
NEXT_STEP = "Request repeat rate by monthly cohort and gross margin after cold-chain cost"


@dataclass
class DemoData:
    trend: dict[str, Any]
    signals: list[dict[str, Any]]
    focus: dict[str, Any]
    compare: list[dict[str, Any]]
    engine: dict[str, Any]
    thesis: dict[str, Any]
    challenge: dict[str, Any]
    scenario: dict[str, Any]


def load(repo: Repository) -> DemoData | None:
    """Return everything the demo needs, or None if the user has deleted or changed a required record."""
    db = repo.db
    trend = next((t for t in repo.trends() if t["slug"] == TREND), None)
    ids = {r["slug"]: r["id"] for r in db.query("SELECT id, slug FROM companies WHERE slug IS NOT NULL")}
    engine = db.one("SELECT * FROM engine_runs WHERE origin = 'seed' ORDER BY id LIMIT 1")
    if not trend or not engine or any(s not in ids for s in COMPARE):
        return None
    focus = repo.company(ids[FOCUS])
    thesis = db.one("SELECT * FROM theses WHERE company_id = ? AND origin = 'seed' ORDER BY id LIMIT 1", [ids[FOCUS]])
    scenario = db.one("SELECT * FROM economics_scenarios WHERE company_id = ? AND origin = 'seed' ORDER BY id LIMIT 1", [ids[FOCUS]])
    challenge = db.one("SELECT * FROM thesis_challenges WHERE thesis_id = ? AND origin = 'seed'", [thesis["id"]]) if thesis else None
    signals = repo.signals(trend_id=trend["id"])
    if not (focus and focus["dimensions"] and focus["business_analysis"] and thesis and scenario and challenge and signals):
        return None
    return DemoData(trend, signals, focus, [repo.company(ids[s]) for s in COMPARE], engine, thesis, challenge, scenario)
