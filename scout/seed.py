"""Loads the initial research dataset into an empty database."""

from __future__ import annotations

import copy
import json
from datetime import date

from . import config
from .db import Database, now
from .economics import EconomicsInputs
from .models import CompanyIn, PipelineIn, SignalIn, TrendIn
from .repository import DuplicateError, Repository, canonical_url
from .seed_data import companies as co
from .seed_data import engine, evidence, scores, sources, theses, trends
from .seed_data import pipeline as pipe


def _claims(items: list[tuple]) -> list[dict]:
    return [{"type": t, "text": text, "refs": refs} for t, text, refs in items]


def load_seed(db: Database) -> None:
    repo = Repository(db)
    src: dict[str, int] = {}

    def add_source(ref: str, row: tuple) -> None:
        title, publisher, url, published, access = row
        src[ref] = db.insert(
            "sources",
            {
                "ref": ref,
                "title": title,
                "publisher": publisher,
                "url": canonical_url(url),
                "published_date": published,
                "retrieved_date": sources.RETRIEVED,
                "access_level": access,
            },
        )

    for ref, row in sources.SOURCES.items():
        add_source(ref, row)
    for slug, path in sources.DIRECTORY.items():
        add_source(
            f"dir_{slug}", (f"{co.COMPANIES[slug][0]}: company profile", "Inc42", f"https://inc42.com/company/{path}/", None, "directory")
        )

    cid: dict[str, int] = {}
    for slug, values in co.COMPANIES.items():
        model = CompanyIn(**dict(zip(co.FIELDS, values, strict=True)))
        cid[slug] = repo.add_company(model, origin="seed")
        analysis = {k: {"type": t, "text": text, "refs": refs} for k, (t, text, refs) in theses.BUSINESS.get(slug, {}).items()}
        db.update(
            "companies",
            cid[slug],
            {"slug": slug, "business_analysis": analysis or None, "website_source_id": src[f"dir_{slug}"] if model.website else None},
        )
        for name, role, background, ref in co.FOUNDERS.get(slug, []):
            db.insert("founders", {"company_id": cid[slug], "name": name, "role": role, "background": background, "source_id": src[ref]})
        if slug in co.METRICS:
            period, ref, metrics = co.METRICS[slug]
            for metric, value in metrics.items():
                db.insert(
                    "metrics", {"company_id": cid[slug], "period": period, "metric": metric, "value_cr": value, "source_id": src[ref]}
                )

    tid: dict[str, int] = {}
    for slug, data in trends.TRENDS.items():
        tid[slug] = db.insert("trends", {**TrendIn(**data).model_dump(), "slug": slug, "origin": "seed"})
        for company, reason in trends.TREND_COMPANIES.get(slug, {}).items():
            repo.link_company(tid[slug], cid[company], reason)

    for ref, company, trend, kind, direction, source, claim in evidence.EVIDENCE:
        db.insert(
            "evidence",
            {
                "ref": ref,
                "company_id": cid.get(company),
                "trend_id": tid.get(trend),
                "claim": claim,
                "evidence_type": kind,
                "direction": direction,
                "source_id": src.get(source),
                "origin": "seed",
            },
        )

    for ref, category, trend, company, relevance, summary, why in trends.SIGNALS:
        db.insert(
            "signals",
            {
                "headline": sources.SOURCES[ref][0],
                "source_id": src[ref],
                "category": category,
                "summary": summary,
                "why_it_matters": why,
                "relevance": relevance,
                "trend_id": tid.get(trend),
                "company_id": cid.get(company),
                "origin": "seed",
            },
        )

    for slug, (rows, missing) in scores.SCORES.items():
        dims = {k: {"score": s, "reasoning": why, "evidence_refs": refs} for k, (s, why, refs) in zip(scores.KEYS, rows, strict=True)}
        repo.save_score(cid[slug], dims, missing, origin="seed")

    for slug, t in theses.THESES.items():
        content = {k: {"narrative": n, "claims": _claims(c)} for k, (n, c) in t["sections"].items()}
        thesis_id = repo.save_thesis(cid[slug], t["conclusion"], t["rationale"], content, origin="seed")
        repo.save_challenge(
            thesis_id,
            {
                "verdict": t["verdict"],
                "kill_criteria": t["kill"],
                "suggested_conclusion": t["suggested"],
                "challenges": [
                    {"area": a, "severity": s, "challenge": c, "type": ty, "refs": r, "resolving_test": test}
                    for a, s, c, ty, r, test in t["challenges"]
                ],
            },
            origin="seed",
        )

    for slug, (name, inputs, note) in theses.SCENARIOS.items():
        db.insert(
            "economics_scenarios",
            {"company_id": cid[slug], "name": name, "notes": note, "origin": "seed", "inputs": EconomicsInputs(**inputs).model_dump()},
        )

    output = copy.deepcopy(engine.ENGINE)
    for item in output["companies"]:
        item["company_id"] = cid[item["company_id"]]
    db.insert("engine_runs", {"title": output["title"], "signal_text": engine.SIGNAL, "output": output, "origin": "seed"})

    for slug, (stage, priority, status, step) in pipe.PIPELINE.items():
        repo.save_pipeline(cid[slug], PipelineIn(stage=stage, priority=priority, research_status=status, next_step=step), log=False)

    db.execute("DELETE FROM activity")  # seeding is one event, not twenty
    repo.log(
        "System",
        f"Loaded the initial research dataset: {len(cid)} companies, {len(tid)} trends, "
        f"{len(trends.SIGNALS)} signals and {len(theses.THESES)} example theses",
    )
    db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('seeded_at', ?)", [now()])


def load_live_signals(db: Database) -> int:
    """Import signals collected by the scheduled GitHub Action, if the file exists."""
    path = config.LIVE_SIGNALS_PATH
    if not path.exists():
        return 0
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return 0
    repo, added = Repository(db), 0
    for item in items if isinstance(items, list) else []:
        try:
            retrieved = date.fromisoformat(item.pop("retrieved_date")).isoformat()
            repo.add_signal(SignalIn(**item), origin="rss", access_level="rss_entry", retrieved=retrieved)
            added += 1
        except (DuplicateError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return added


def ensure_ready(db: Database) -> None:
    """Seed an empty database once. A database the user has emptied on purpose stays empty."""
    if db.scalar("SELECT value FROM meta WHERE key = 'seeded_at'") is None:
        load_seed(db)
    load_live_signals(db)


def reset(db: Database) -> None:
    db.wipe()
    ensure_ready(db)
