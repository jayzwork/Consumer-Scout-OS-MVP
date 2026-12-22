"""SQLite persistence: schema, connection handling and generic CRUD.

Table and column names never come from user input unchecked: every write is filtered against
the live schema, and every value is bound as a parameter.
"""

from __future__ import annotations

import json
import sqlite3
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY, ref TEXT UNIQUE, title TEXT NOT NULL, publisher TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE CHECK (url LIKE 'http://%' OR url LIKE 'https://%'),
    published_date TEXT, retrieved_date TEXT NOT NULL, access_level TEXT NOT NULL DEFAULT 'user_entered', notes TEXT
);
CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE, website TEXT,
    website_source_id INTEGER REFERENCES sources(id) ON DELETE SET NULL,
    description TEXT, category TEXT NOT NULL, subcategory TEXT, geography TEXT, founding_year INTEGER,
    business_model TEXT, customer_segment TEXT, product_offering TEXT, distribution_channels TEXT,
    funding_stage TEXT DEFAULT 'Unavailable', funding_summary TEXT, known_investors TEXT, competitors TEXT,
    stage_fit TEXT DEFAULT 'Early-stage fit', positioning TEXT, differentiation TEXT, pricing TEXT,
    advantages TEXT, risks TEXT, business_analysis TEXT, origin TEXT NOT NULL DEFAULT 'user',
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS founders (
    id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name TEXT NOT NULL, role TEXT, background TEXT, source_id INTEGER REFERENCES sources(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL, UNIQUE (company_id, name)
);
CREATE TABLE IF NOT EXISTS trends (
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name TEXT NOT NULL UNIQUE, category TEXT NOT NULL,
    momentum TEXT NOT NULL CHECK (momentum IN ('Emerging','Accelerating','Established','Declining')),
    momentum_rationale TEXT, behaviour_change TEXT NOT NULL, drivers TEXT, segment TEXT, market_implications TEXT,
    business_models TEXT, investment_implications TEXT, market_size_note TEXT, origin TEXT NOT NULL DEFAULT 'user',
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trend_companies (
    trend_id INTEGER NOT NULL REFERENCES trends(id) ON DELETE CASCADE,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    relevance TEXT, PRIMARY KEY (trend_id, company_id)
);
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY, headline TEXT NOT NULL, source_id INTEGER NOT NULL UNIQUE REFERENCES sources(id),
    category TEXT NOT NULL, summary TEXT, why_it_matters TEXT, relevance INTEGER CHECK (relevance BETWEEN 0 AND 100),
    trend_id INTEGER REFERENCES trends(id) ON DELETE SET NULL,
    company_id INTEGER REFERENCES companies(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'New', origin TEXT NOT NULL DEFAULT 'user', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evidence (
    id INTEGER PRIMARY KEY, ref TEXT NOT NULL UNIQUE,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    trend_id INTEGER REFERENCES trends(id) ON DELETE CASCADE,
    claim TEXT NOT NULL,
    evidence_type TEXT NOT NULL CHECK (evidence_type IN
        ('verified_fact','source_supported','interpretation','assumption','unknown')),
    direction TEXT NOT NULL DEFAULT 'neutral' CHECK (direction IN ('supports','challenges','neutral')),
    source_id INTEGER REFERENCES sources(id), origin TEXT NOT NULL DEFAULT 'user', created_at TEXT NOT NULL,
    CHECK (evidence_type NOT IN ('verified_fact','source_supported') OR source_id IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    period TEXT NOT NULL, metric TEXT NOT NULL, value_cr REAL NOT NULL,
    source_id INTEGER NOT NULL REFERENCES sources(id), UNIQUE (company_id, period, metric)
);
CREATE TABLE IF NOT EXISTS research_notes (
    id INTEGER PRIMARY KEY, company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE, title TEXT NOT NULL,
    body TEXT NOT NULL, evidence_type TEXT NOT NULL DEFAULT 'interpretation', origin TEXT NOT NULL DEFAULT 'user',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS theses (
    id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    version INTEGER NOT NULL, conclusion TEXT NOT NULL, conclusion_rationale TEXT, content TEXT NOT NULL,
    origin TEXT NOT NULL DEFAULT 'user', created_at TEXT NOT NULL, UNIQUE (company_id, version)
);
CREATE TABLE IF NOT EXISTS thesis_challenges (
    id INTEGER PRIMARY KEY, thesis_id INTEGER NOT NULL REFERENCES theses(id) ON DELETE CASCADE,
    content TEXT NOT NULL, origin TEXT NOT NULL DEFAULT 'user', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS opportunity_scores (
    id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    dimensions TEXT NOT NULL, overall REAL NOT NULL CHECK (overall BETWEEN 0 AND 100),
    confidence TEXT NOT NULL CHECK (confidence IN ('Low','Medium','High')), missing_information TEXT, note TEXT,
    origin TEXT NOT NULL DEFAULT 'user', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pipeline (
    id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL UNIQUE REFERENCES companies(id) ON DELETE CASCADE,
    stage TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'Medium', research_status TEXT NOT NULL DEFAULT 'Not started',
    next_step TEXT, follow_up_date TEXT, meeting_date TEXT, notes TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS interactions (
    id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    founder_id INTEGER REFERENCES founders(id) ON DELETE SET NULL, kind TEXT NOT NULL, occurred_on TEXT NOT NULL,
    summary TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS economics_scenarios (
    id INTEGER PRIMARY KEY, company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE, name TEXT NOT NULL,
    inputs TEXT NOT NULL, notes TEXT, origin TEXT NOT NULL DEFAULT 'user', created_at TEXT NOT NULL,
    UNIQUE (company_id, name)
);
CREATE TABLE IF NOT EXISTS engine_runs (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, signal_text TEXT NOT NULL, output TEXT NOT NULL,
    origin TEXT NOT NULL DEFAULT 'user', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ai_runs (
    id INTEGER PRIMARY KEY, task TEXT NOT NULL, model TEXT NOT NULL, input_hash TEXT NOT NULL, output TEXT,
    input_tokens INTEGER DEFAULT 0, output_tokens INTEGER DEFAULT 0, cost_usd REAL DEFAULT 0,
    status TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY, kind TEXT NOT NULL, entity_type TEXT, entity_id INTEGER, message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE INDEX IF NOT EXISTS ix_evidence_company ON evidence(company_id);
CREATE INDEX IF NOT EXISTS ix_evidence_trend ON evidence(trend_id);
CREATE INDEX IF NOT EXISTS ix_scores_company ON opportunity_scores(company_id, id);
CREATE INDEX IF NOT EXISTS ix_ai_hash ON ai_runs(input_hash);
"""

JSON_COLUMNS = {
    "drivers",
    "business_models",
    "business_analysis",
    "content",
    "dimensions",
    "missing_information",
    "inputs",
    "output",
}
REQUIRED_TABLES = {
    "companies",
    "founders",
    "signals",
    "trends",
    "research_notes",
    "theses",
    "opportunity_scores",
    "pipeline",
    "interactions",
    "sources",
    "activity",
    "evidence",
}


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Database:
    """Thin wrapper around one SQLite file. A connection is opened per operation, so it is thread safe."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            self.columns = {t: {r[1] for r in conn.execute(f"PRAGMA table_info({t})")} for t in tables}

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # -- helpers ---------------------------------------------------------------------------
    def _check(self, table: str) -> None:
        if table not in self.columns:
            raise ValueError(f"Unknown table: {table}")

    def _encode(self, table: str, data: dict[str, Any]) -> dict[str, Any]:
        self._check(table)
        unknown = set(data) - self.columns[table]
        if unknown:
            raise ValueError(f"Unknown column(s) for {table}: {', '.join(sorted(unknown))}")
        return {k: json.dumps(v, ensure_ascii=False) if k in JSON_COLUMNS and v is not None else v for k, v in data.items()}

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict[str, Any]:
        out = dict(row)
        for key in JSON_COLUMNS & out.keys():
            if isinstance(out[key], str):
                try:
                    out[key] = json.loads(out[key])
                except json.JSONDecodeError:
                    out[key] = None
        return out

    # -- CRUD ------------------------------------------------------------------------------
    def insert(self, table: str, data: dict[str, Any]) -> int:
        data = dict(data)
        self._check(table)
        for col in ("created_at", "updated_at"):
            if col in self.columns[table]:
                data.setdefault(col, now())
        row = self._encode(table, data)
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        with self.connect() as conn:
            return int(conn.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", list(row.values())).lastrowid)

    def update(self, table: str, row_id: int, data: dict[str, Any]) -> None:
        data = dict(data)
        self._check(table)
        if "updated_at" in self.columns[table]:
            data["updated_at"] = now()
        row = self._encode(table, data)
        sets = ", ".join(f"{c} = ?" for c in row)
        with self.connect() as conn:
            conn.execute(f"UPDATE {table} SET {sets} WHERE id = ?", [*row.values(), row_id])

    def delete(self, table: str, row_id: int) -> None:
        self._check(table)
        with self.connect() as conn:
            conn.execute(f"DELETE FROM {table} WHERE id = ?", [row_id])

    def get(self, table: str, row_id: int | None) -> dict[str, Any] | None:
        self._check(table)
        return self.one(f"SELECT * FROM {table} WHERE id = ?", [row_id])

    def query(self, sql: str, params: list[Any] | tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with self.connect() as conn:
            return [self._decode(r) for r in conn.execute(sql, params).fetchall()]

    def one(self, sql: str, params: list[Any] | tuple[Any, ...] = ()) -> dict[str, Any] | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def scalar(self, sql: str, params: list[Any] | tuple[Any, ...] = ()) -> Any:
        with self.connect() as conn:
            row = conn.execute(sql, params).fetchone()
            return row[0] if row else None

    def execute(self, sql: str, params: list[Any] | tuple[Any, ...] = ()) -> None:
        with self.connect() as conn:
            conn.execute(sql, params)

    # -- backup ----------------------------------------------------------------------------
    def backup_bytes(self) -> bytes:
        """Consistent snapshot of the whole database, safe while the app is running."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "backup.db"
            dest = sqlite3.connect(target)
            try:
                with self.connect() as src:
                    src.backup(dest)
            finally:
                dest.close()
            return target.read_bytes()

    def restore_bytes(self, payload: bytes) -> None:
        """Replace all data with a backup after checking that it is a healthy Consumer Scout OS database."""
        if not payload.startswith(b"SQLite format 3\x00"):
            raise ValueError("That file is not a SQLite database.")
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "restore.db"
            candidate.write_bytes(payload)
            src = sqlite3.connect(candidate)
            try:
                if src.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("The backup failed its integrity check.")
                tables = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                extra = src.execute("SELECT COUNT(*) FROM sqlite_master WHERE type IN ('trigger','view')").fetchone()[0]
                if not tables >= REQUIRED_TABLES or extra:
                    raise ValueError("That database was not created by Consumer Scout OS.")
                for table, cols in self.columns.items():
                    if table in tables:
                        found = {r[1] for r in src.execute(f"PRAGMA table_info({table})")}
                        if found != cols:
                            raise ValueError(f"The backup uses a different version of the '{table}' table.")
                dest = sqlite3.connect(self.path, timeout=15)
                try:
                    src.backup(dest)
                finally:
                    dest.close()
            except sqlite3.DatabaseError as exc:
                raise ValueError("The backup file is damaged.") from exc
            finally:
                src.close()
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    def wipe(self) -> None:
        """Empty every table. Foreign keys are off on this raw connection, so order does not matter."""
        conn = sqlite3.connect(self.path, timeout=15)
        try:
            for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
                conn.execute(f"DELETE FROM {name}")
            conn.commit()
        finally:
            conn.close()
