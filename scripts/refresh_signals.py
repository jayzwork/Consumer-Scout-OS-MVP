"""Collect new signals from public feeds into data/live_signals.json. Run by the scheduled GitHub Action.

Usage: python -m scripts.refresh_signals
"""

from __future__ import annotations

import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

from scout import config
from scout.db import Database
from scout.ingestion import FEEDS, IngestReport, RSSSource, SourceAdapter, ingest
from scout.repository import Repository
from scout.seed import ensure_ready

KEEP_DAYS, MAX_ITEMS = 120, 200


def collect(repo: Repository, adapters: list[SourceAdapter]) -> tuple[list[dict], IngestReport]:
    """Ingest into a scratch database that already holds the seed and earlier live signals, then list all feed items."""
    report = ingest(repo, adapters)
    since = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
    items = [
        {
            "title": s["headline"],
            "publisher": s["publisher"],
            "url": s["url"],
            "published_date": s["published_date"],
            "retrieved_date": s["retrieved_date"],
            "category": s["category"],
            "summary": s["summary"],
            "relevance": s["relevance"],
        }
        for s in repo.signals(origins=["rss"])
        if (s["published_date"] or s["retrieved_date"]) >= since
    ]
    return items[:MAX_ITEMS], report


def main() -> int:
    with tempfile.TemporaryDirectory() as folder:
        db = Database(Path(folder) / "scratch.db")
        ensure_ready(db)
        items, report = collect(Repository(db), [RSSSource(f["name"], f["url"]) for f in FEEDS])
    for error in report.errors:
        print(f"warning: {error}")
    print(f"added={report.added} duplicates={report.duplicates} filtered={report.filtered} kept={len(items)}")
    if len(report.errors) == len(FEEDS):
        print("Every feed failed; the existing file was left unchanged.")
        return 1
    config.LIVE_SIGNALS_PATH.parent.mkdir(exist_ok=True)
    config.LIVE_SIGNALS_PATH.write_text(json.dumps(items, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
