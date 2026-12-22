from __future__ import annotations

import pytest

from scout import config
from scout.db import Database
from scout.repository import Repository
from scout.seed import ensure_ready


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    """No test may read real credentials, the real database or live feed data."""
    for name in (
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "SCOUT_MODEL",
        "SCOUT_PUBLIC_DEMO",
        "SCOUT_AI_PASSCODE",
        "SCOUT_AI_SESSION_LIMIT",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SCOUT_DB_PATH", str(tmp_path / "app.db"))
    monkeypatch.setattr(config, "LIVE_SIGNALS_PATH", tmp_path / "live_signals.json")


@pytest.fixture
def empty_repo(tmp_path) -> Repository:
    return Repository(Database(tmp_path / "empty.db"))


@pytest.fixture
def repo(tmp_path) -> Repository:
    db = Database(tmp_path / "seeded.db")
    ensure_ready(db)
    return Repository(db)


@pytest.fixture
def by_slug(repo):
    return lambda slug: repo.db.scalar("SELECT id FROM companies WHERE slug = ?", [slug])
