"""Domain operations on top of the database: validation, duplicate prevention and activity logging."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from . import config, scoring
from .db import Database
from .models import CompanyIn, EvidenceIn, InteractionIn, PipelineIn, SignalIn, SourceIn, TrendIn


class DuplicateError(ValueError):
    """Raised when a record already exists."""


def name_key(name: str) -> str:
    """Normalise a company name so 'The Whole Truth Foods Pvt. Ltd.' and 'whole truth foods' collide."""
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower() or name.lower()
    text = re.sub(r"\b(pvt|private|ltd|limited|inc|llp|the)\b", " ", text)
    return re.sub(r"[^a-z0-9]+", "", text) or name.strip().lower()


def domain(url: str | None) -> str | None:
    if not url:
        return None
    host = (urlsplit(url).hostname or "").lower()
    return host.removeprefix("www.") or None


def canonical_url(url: str) -> str:
    """Strip tracking parameters and fragments so the same article is not stored twice."""
    parts = urlsplit(url.strip())
    query = [
        (k, v)
        for k, v in parse_qsl(parts.query)
        if not k.lower().startswith(("utm_", "itm_")) and k.lower() not in {"fbclid", "gclid", "ref"}
    ]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/") or "/", urlencode(query), ""))


class Repository:
    def __init__(self, db: Database):
        self.db = db

    # -- activity --------------------------------------------------------------------------
    def log(self, kind: str, message: str, entity_type: str | None = None, entity_id: int | None = None) -> None:
        self.db.insert("activity", {"kind": kind, "message": message, "entity_type": entity_type, "entity_id": entity_id})

    def activity(self, limit: int = 50) -> list[dict[str, Any]]:
        return self.db.query("SELECT * FROM activity ORDER BY id DESC LIMIT ?", [limit])

    # -- sources ---------------------------------------------------------------------------
    def add_source(self, src: SourceIn, access_level: str = "user_entered", retrieved: str | None = None) -> int:
        url = canonical_url(src.url)
        existing = self.db.one("SELECT id FROM sources WHERE url = ?", [url])
        if existing:
            return existing["id"]
        return self.db.insert(
            "sources",
            {
                "title": src.title,
                "publisher": src.publisher,
                "url": url,
                "published_date": src.published_date.isoformat() if src.published_date else None,
                "retrieved_date": retrieved or date.today().isoformat(),
                "access_level": access_level,
            },
        )

    def sources(self) -> list[dict[str, Any]]:
        return self.db.query("""SELECT s.*, (SELECT COUNT(*) FROM evidence e WHERE e.source_id = s.id) AS evidence_count
                                FROM sources s ORDER BY COALESCE(published_date,'') DESC, id DESC""")

    # -- companies -------------------------------------------------------------------------
    def _duplicate(self, company: CompanyIn, ignore_id: int | None = None) -> str | None:
        key, site = name_key(company.name), domain(company.website)
        for row in self.db.query("SELECT id, name, name_key, website FROM companies"):
            if row["id"] == ignore_id:
                continue
            if row["name_key"] == key or (site and domain(row["website"]) == site):
                return row["name"]
        return None

    def add_company(self, company: CompanyIn, origin: str = "user") -> int:
        clash = self._duplicate(company)
        if clash:
            raise DuplicateError(f"{clash} is already tracked under the same name or website.")
        cid = self.db.insert("companies", {**company.model_dump(), "name_key": name_key(company.name), "origin": origin})
        self.log("Company", f"Added {company.name}", "company", cid)
        return cid

    def update_company(self, company_id: int, company: CompanyIn) -> None:
        clash = self._duplicate(company, company_id)
        if clash:
            raise DuplicateError(f"{clash} is already tracked under the same name or website.")
        data = {**company.model_dump(), "name_key": name_key(company.name)}
        if domain(company.website) != domain((self.db.get("companies", company_id) or {}).get("website")):
            data["website_source_id"] = None
        self.db.update("companies", company_id, data)
        self.log("Company", f"Edited the profile of {company.name}", "company", company_id)

    def delete_company(self, company_id: int) -> None:
        row = self.db.get("companies", company_id)
        if row:
            self.db.delete("companies", company_id)
            self.log("Company", f"Deleted {row['name']} and its linked research")

    def company(self, company_id: int | None) -> dict[str, Any] | None:
        return next(iter(self.companies(company_ids=[company_id])), None) if company_id else None

    def companies(
        self,
        search: str = "",
        categories: list[str] | None = None,
        stages: list[str] | None = None,
        geographies: list[str] | None = None,
        fits: list[str] | None = None,
        min_score: float = 0,
        sort: str = "Score",
        company_ids: list[int] | None = None,
    ) -> list[dict[str, Any]]:
        """Search, filter and sort companies, joined with the current score and pipeline stage."""
        where, params = ["1=1"], []
        for word in search.split():
            fields = (
                "name",
                "description",
                "category",
                "subcategory",
                "product_offering",
                "business_model",
                "customer_segment",
                "known_investors",
                "geography",
            )
            clause = " OR ".join(f"COALESCE(c.{f},'') LIKE ? ESCAPE '\\'" for f in fields)
            where.append(f"({clause} OR EXISTS (SELECT 1 FROM founders f WHERE f.company_id = c.id AND f.name LIKE ? ESCAPE '\\'))")
            like = "%" + word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            params += [like] * (len(fields) + 1)
        for column, values in (
            ("category", categories),
            ("funding_stage", stages),
            ("geography", geographies),
            ("stage_fit", fits),
            ("id", company_ids),
        ):
            if values:
                where.append(f"c.{column} IN ({', '.join('?' for _ in values)})")
                params += values
        if min_score:
            where.append("s.overall >= ?")
            params.append(min_score)
        order = {
            "Score": "s.overall DESC NULLS LAST, c.name",
            "Name": "c.name COLLATE NOCASE",
            "Founding year": "c.founding_year DESC NULLS LAST, c.name",
            "Recently updated": "c.updated_at DESC, c.id DESC",
        }.get(sort, "c.name")
        return self.db.query(
            f"""
            SELECT c.*, s.overall, s.confidence, s.dimensions, s.missing_information, s.origin AS score_origin,
                   p.stage AS pipeline_stage, p.priority
            FROM companies c
            LEFT JOIN opportunity_scores s ON s.id = (SELECT MAX(id) FROM opportunity_scores WHERE company_id = c.id)
            LEFT JOIN pipeline p ON p.company_id = c.id
            WHERE {" AND ".join(where)} ORDER BY {order}""",
            params,
        )

    def founders(self, company_id: int) -> list[dict[str, Any]]:
        return self.db.query(
            """SELECT f.*, s.url AS source_url, s.publisher FROM founders f
                                LEFT JOIN sources s ON s.id = f.source_id WHERE company_id = ? ORDER BY f.id""",
            [company_id],
        )

    def add_founder(self, company_id: int, name: str, role: str = "", background: str = "", source_id: int | None = None) -> int:
        name = name.strip()
        if not name:
            raise ValueError("Enter the founder's name.")
        if self.db.one("SELECT id FROM founders WHERE company_id = ? AND lower(name) = lower(?)", [company_id, name]):
            raise DuplicateError(f"{name} is already listed for this company.")
        fid = self.db.insert(
            "founders",
            {
                "company_id": company_id,
                "name": name,
                "role": role.strip() or None,
                "background": background.strip() or None,
                "source_id": source_id,
            },
        )
        self.log("Founder", f"Added founder {name}", "company", company_id)
        return fid

    # -- evidence --------------------------------------------------------------------------
    def evidence(self, company_id: int | None = None, trend_id: int | None = None) -> list[dict[str, Any]]:
        where, params = ["1=1"], []
        if company_id:
            where.append("e.company_id = ?")
            params.append(company_id)
        if trend_id:
            where.append("e.trend_id = ?")
            params.append(trend_id)
        return self.db.query(
            f"""SELECT e.*, s.title AS source_title, s.publisher, s.url AS source_url,
                                 s.published_date, s.access_level FROM evidence e
                                 LEFT JOIN sources s ON s.id = e.source_id
                                 WHERE {" AND ".join(where)} ORDER BY e.id""",
            params,
        )

    def add_evidence(self, item: EvidenceIn, company_id: int | None = None, trend_id: int | None = None) -> int:
        if not company_id and not trend_id:
            raise ValueError("Link evidence to a company or a trend.")
        source_id = self.add_source(item.source) if item.source else None
        number = (self.db.scalar("SELECT COALESCE(MAX(id), 0) FROM evidence") or 0) + 1
        eid = self.db.insert(
            "evidence",
            {
                "ref": f"U{number}",
                "claim": item.claim,
                "evidence_type": item.evidence_type,
                "direction": item.direction,
                "source_id": source_id,
                "company_id": company_id,
                "trend_id": trend_id,
            },
        )
        self.log(
            "Evidence",
            f"Added {config.EVIDENCE_TYPES[item.evidence_type].lower()} to the ledger",
            "company" if company_id else "trend",
            company_id or trend_id,
        )
        return eid

    # -- signals ---------------------------------------------------------------------------
    def add_signal(self, sig: SignalIn, origin: str = "user", access_level: str = "user_entered", retrieved: str | None = None) -> int:
        url = canonical_url(sig.url)
        if self.db.one("SELECT g.id FROM signals g JOIN sources s ON s.id = g.source_id WHERE s.url = ?", [url]):
            raise DuplicateError("A signal from this source link already exists.")
        key = re.sub(r"\W+", "", sig.title.lower())
        for row in self.db.query("SELECT headline FROM signals"):
            if re.sub(r"\W+", "", row["headline"].lower()) == key:
                raise DuplicateError("A signal with this headline already exists.")
        source_id = self.add_source(sig, access_level, retrieved)
        sid = self.db.insert(
            "signals",
            {
                "headline": sig.title,
                "source_id": source_id,
                "category": sig.category,
                "summary": sig.summary,
                "why_it_matters": sig.why_it_matters,
                "relevance": sig.relevance,
                "trend_id": sig.trend_id,
                "origin": origin,
            },
        )
        if origin == "user":
            self.log("Signal", f"Added signal: {sig.title}", "signal", sid)
        return sid

    def signals(
        self,
        search: str = "",
        categories: list[str] | None = None,
        trend_id: int | None = None,
        origins: list[str] | None = None,
        include_dismissed: bool = False,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        where, params = ["1=1"], []
        if search:
            where.append("(g.headline LIKE ? OR g.summary LIKE ?)")
            params += [f"%{search}%"] * 2
        for column, values in (("category", categories), ("origin", origins)):
            if values:
                where.append(f"g.{column} IN ({', '.join('?' for _ in values)})")
                params += values
        if trend_id:
            where.append("g.trend_id = ?")
            params.append(trend_id)
        if not include_dismissed:
            where.append("g.status != 'Dismissed'")
        return self.db.query(
            f"""
            SELECT g.*, s.publisher, s.url, s.published_date, s.retrieved_date, s.access_level, t.name AS trend_name,
                   c.name AS company_name
            FROM signals g JOIN sources s ON s.id = g.source_id
            LEFT JOIN trends t ON t.id = g.trend_id LEFT JOIN companies c ON c.id = g.company_id
            WHERE {" AND ".join(where)} ORDER BY COALESCE(s.published_date, s.retrieved_date) DESC, g.id
            {"LIMIT " + str(int(limit)) if limit else ""}""",
            params,
        )

    # -- trends ----------------------------------------------------------------------------
    def trends(self) -> list[dict[str, Any]]:
        return self.db.query("""
            SELECT t.*, (SELECT COUNT(*) FROM signals g WHERE g.trend_id = t.id AND g.status != 'Dismissed') AS signal_count,
                   (SELECT COUNT(*) FROM trend_companies x WHERE x.trend_id = t.id) AS company_count,
                   (SELECT COUNT(*) FROM evidence e WHERE e.trend_id = t.id AND e.direction='supports') AS supporting,
                   (SELECT COUNT(*) FROM evidence e WHERE e.trend_id = t.id AND e.direction='challenges') AS challenging
            FROM trends t ORDER BY CASE t.momentum WHEN 'Accelerating' THEN 0 WHEN 'Emerging' THEN 1
                 WHEN 'Established' THEN 2 ELSE 3 END, t.id""")

    def save_trend(self, trend: TrendIn, trend_id: int | None = None, origin: str = "user") -> int:
        clash = self.db.one("SELECT id FROM trends WHERE lower(name) = lower(?)", [trend.name])
        if clash and clash["id"] != trend_id:
            raise DuplicateError("A trend with this name already exists.")
        if trend_id:
            self.db.update("trends", trend_id, trend.model_dump())
        else:
            trend_id = self.db.insert("trends", {**trend.model_dump(), "origin": origin})
        self.log("Trend", f"Saved trend: {trend.name}", "trend", trend_id)
        return trend_id

    def trend_companies(self, trend_id: int) -> list[dict[str, Any]]:
        return self.db.query(
            """
            SELECT c.*, x.relevance, s.overall, s.confidence, p.stage AS pipeline_stage
            FROM trend_companies x JOIN companies c ON c.id = x.company_id
            LEFT JOIN opportunity_scores s ON s.id = (SELECT MAX(id) FROM opportunity_scores WHERE company_id = c.id)
            LEFT JOIN pipeline p ON p.company_id = c.id
            WHERE x.trend_id = ? ORDER BY s.overall DESC NULLS LAST""",
            [trend_id],
        )

    def link_company(self, trend_id: int, company_id: int, relevance: str) -> None:
        self.db.execute(
            """INSERT INTO trend_companies (trend_id, company_id, relevance) VALUES (?, ?, ?)
                           ON CONFLICT (trend_id, company_id) DO UPDATE SET relevance = excluded.relevance""",
            [trend_id, company_id, relevance.strip() or None],
        )

    # -- scores ----------------------------------------------------------------------------
    def save_score(
        self,
        company_id: int,
        dims: dict[str, dict[str, Any]],
        missing: list[str],
        origin: str,
        note: str = "",
        confidence: str | None = None,
    ) -> int:
        """dims maps each dimension key to {score, reasoning, evidence_refs}."""
        total = scoring.overall({k: v["score"] for k, v in dims.items()})
        level = confidence or scoring.confidence(self.evidence(company_id), len(missing))
        sid = self.db.insert(
            "opportunity_scores",
            {
                "company_id": company_id,
                "dimensions": dims,
                "overall": total,
                "confidence": level,
                "missing_information": missing,
                "note": note or None,
                "origin": origin,
            },
        )
        if origin != "seed":
            name = (self.db.get("companies", company_id) or {}).get("name")
            how = "Manually adjusted" if origin == "user" else "Re-scored with Claude:"
            self.log("Score", f"{how} {name} to {total:.1f}/100", "company", company_id)
        return sid

    def score_history(self, company_id: int) -> list[dict[str, Any]]:
        return self.db.query("SELECT * FROM opportunity_scores WHERE company_id = ? ORDER BY id DESC", [company_id])

    # -- theses ----------------------------------------------------------------------------
    def save_thesis(self, company_id: int, conclusion: str, rationale: str, content: dict[str, Any], origin: str) -> int:
        if conclusion not in config.CONCLUSIONS:
            raise ValueError("Conclusion must be one of the four preliminary conclusions.")
        version = (self.db.scalar("SELECT MAX(version) FROM theses WHERE company_id = ?", [company_id]) or 0) + 1
        tid = self.db.insert(
            "theses",
            {
                "company_id": company_id,
                "version": version,
                "conclusion": conclusion,
                "conclusion_rationale": rationale,
                "content": content,
                "origin": origin,
            },
        )
        if origin != "seed":
            name = (self.db.get("companies", company_id) or {}).get("name")
            self.log("Thesis", f"Saved thesis v{version} for {name}", "company", company_id)
        return tid

    def theses(self, company_id: int) -> list[dict[str, Any]]:
        return self.db.query("SELECT * FROM theses WHERE company_id = ? ORDER BY version DESC", [company_id])

    def current_theses(self) -> list[dict[str, Any]]:
        return self.db.query("""SELECT t.*, c.name AS company_name, c.category FROM theses t
                                JOIN companies c ON c.id = t.company_id
                                WHERE t.version = (SELECT MAX(version) FROM theses WHERE company_id = t.company_id)
                                ORDER BY t.id""")

    def challenge(self, thesis_id: int) -> dict[str, Any] | None:
        return self.db.one("SELECT * FROM thesis_challenges WHERE thesis_id = ? ORDER BY id DESC LIMIT 1", [thesis_id])

    def save_challenge(self, thesis_id: int, content: dict[str, Any], origin: str) -> int:
        cid = self.db.insert("thesis_challenges", {"thesis_id": thesis_id, "content": content, "origin": origin})
        if origin != "seed":
            thesis = self.db.get("theses", thesis_id) or {}
            name = (self.db.get("companies", thesis.get("company_id")) or {}).get("name")
            self.log("Thesis", f"Challenged thesis v{thesis.get('version')} for {name}", "company", thesis.get("company_id"))
        return cid

    # -- pipeline --------------------------------------------------------------------------
    def save_pipeline(self, company_id: int, item: PipelineIn, log: bool = True) -> None:
        before = self.db.one("SELECT * FROM pipeline WHERE company_id = ?", [company_id])
        data = item.model_dump(mode="json")
        name = (self.db.get("companies", company_id) or {}).get("name")
        if before:
            self.db.update("pipeline", before["id"], data)
            message = (
                f"Moved {name} from {before['stage']} to {item.stage}"
                if before["stage"] != item.stage
                else f"Updated pipeline details for {name}"
            )
        else:
            self.db.insert("pipeline", {**data, "company_id": company_id})
            message = f"Added {name} to the pipeline at {item.stage}"
        if log:
            self.log("Pipeline", message, "company", company_id)

    def move_stage(self, company_id: int, stage: str) -> None:
        row = self.db.one("SELECT * FROM pipeline WHERE company_id = ?", [company_id])
        if row and row["stage"] == stage:
            return
        keep = {k: row[k] for k in PipelineIn.model_fields} if row else {}
        self.save_pipeline(company_id, PipelineIn(**{**keep, "stage": stage}))

    def remove_from_pipeline(self, company_id: int) -> None:
        name = (self.db.get("companies", company_id) or {}).get("name")
        self.db.execute("DELETE FROM pipeline WHERE company_id = ?", [company_id])
        self.log("Pipeline", f"Removed {name} from the pipeline", "company", company_id)

    def pipeline(self) -> list[dict[str, Any]]:
        return self.db.query("""
            SELECT p.*, c.name, c.category, c.funding_stage, c.stage_fit, s.overall, s.confidence,
                   (SELECT group_concat(f.name, ', ') FROM founders f WHERE f.company_id = c.id) AS founders,
                   (SELECT COUNT(*) FROM interactions i WHERE i.company_id = c.id) AS interaction_count
            FROM pipeline p JOIN companies c ON c.id = p.company_id
            LEFT JOIN opportunity_scores s ON s.id = (SELECT MAX(id) FROM opportunity_scores WHERE company_id = c.id)
            ORDER BY CASE p.priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END, s.overall DESC NULLS LAST""")

    def add_interaction(self, company_id: int, item: InteractionIn) -> int:
        iid = self.db.insert("interactions", {**item.model_dump(mode="json"), "company_id": company_id})
        name = (self.db.get("companies", company_id) or {}).get("name")
        self.log("Interaction", f"Logged {item.kind.lower()} with {name}", "company", company_id)
        return iid

    def interactions(self, company_id: int) -> list[dict[str, Any]]:
        return self.db.query(
            """SELECT i.*, f.name AS founder_name FROM interactions i
                                LEFT JOIN founders f ON f.id = i.founder_id
                                WHERE i.company_id = ? ORDER BY occurred_on DESC, i.id DESC""",
            [company_id],
        )

    # -- notes and metrics -----------------------------------------------------------------
    def notes(self, company_id: int) -> list[dict[str, Any]]:
        return self.db.query("SELECT * FROM research_notes WHERE company_id = ? ORDER BY id DESC", [company_id])

    def add_note(self, company_id: int, title: str, body: str, origin: str = "user", evidence_type: str = "interpretation") -> int:
        if not title.strip() or not body.strip():
            raise ValueError("A note needs a title and some text.")
        nid = self.db.insert(
            "research_notes",
            {"company_id": company_id, "title": title.strip(), "body": body.strip(), "origin": origin, "evidence_type": evidence_type},
        )
        self.log("Research", f"Added note: {title.strip()}", "company", company_id)
        return nid

    def metrics(self, company_id: int | None = None) -> list[dict[str, Any]]:
        clause, params = ("WHERE m.company_id = ?", [company_id]) if company_id else ("", [])
        return self.db.query(
            f"""SELECT m.*, c.name, c.category, s.url AS source_url, s.publisher FROM metrics m
                                 JOIN companies c ON c.id = m.company_id JOIN sources s ON s.id = m.source_id
                                 {clause} ORDER BY c.name, m.period, m.metric""",
            params,
        )

    # -- overview --------------------------------------------------------------------------
    def kpis(self) -> dict[str, int]:
        since = (date.today() - timedelta(days=config.RECENT_DAYS)).isoformat()
        marks = ", ".join("?" for _ in config.ACTIVE_STAGES)
        latest = "o.id = (SELECT MAX(id) FROM opportunity_scores WHERE company_id = o.company_id)"
        one = self.db.scalar
        return {
            "companies": one("SELECT COUNT(*) FROM companies"),
            "trends": one("SELECT COUNT(*) FROM trends WHERE momentum IN ('Emerging','Accelerating')"),
            "opportunities": one(
                f"""SELECT COUNT(*) FROM opportunity_scores o JOIN companies c ON c.id = o.company_id
                                     WHERE {latest} AND o.overall >= ? AND c.stage_fit != 'Comparable only'""",
                [config.OPPORTUNITY_THRESHOLD],
            ),
            "evaluating": one(f"SELECT COUNT(*) FROM pipeline WHERE stage IN ({marks})", config.ACTIVE_STAGES),
            "conviction": one(
                f"""SELECT COUNT(*) FROM theses t JOIN opportunity_scores o ON o.company_id = t.company_id
                                  WHERE {latest} AND o.overall >= ? AND t.conclusion = ? AND t.version =
                                  (SELECT MAX(version) FROM theses WHERE company_id = t.company_id)""",
                [config.OPPORTUNITY_THRESHOLD, config.CONCLUSIONS[0]],
            ),
            "new_signals": one(
                """SELECT COUNT(*) FROM signals g JOIN sources s ON s.id = g.source_id
                                  WHERE g.status != 'Dismissed' AND COALESCE(s.published_date, s.retrieved_date) >= ?""",
                [since],
            ),
        }

    def match_companies(self, text: str, limit: int = 6) -> list[dict[str, Any]]:
        """Keyword retrieval from tracked companies. Returns only records that exist in the database."""
        stop = {
            "the",
            "and",
            "for",
            "with",
            "are",
            "that",
            "this",
            "from",
            "into",
            "more",
            "increasingly",
            "looking",
            "consumers",
            "consumer",
            "indian",
            "india",
            "urban",
            "options",
            "their",
            "they",
            "want",
            "who",
            "high",
            "quality",
            "new",
            "people",
            "brands",
            "brand",
            "products",
            "online",
            "rather",
            "than",
            "over",
            "young",
        }
        words = {w.rstrip("s") for w in re.findall(r"[a-z]{3,}", text.lower())} - {w.rstrip("s") for w in stop}
        scored = []
        for c in self.companies():
            strong = " ".join(str(c.get(f) or "") for f in ("name", "category", "subcategory", "product_offering")).lower()
            weak = " ".join(str(c.get(f) or "") for f in ("description", "customer_segment", "business_model", "positioning")).lower()
            hits = {w for w in words if re.search(rf"\b{re.escape(w)}", strong + " " + weak)}
            points = sum(3 if re.search(rf"\b{re.escape(w)}", strong) else 1 for w in hits)
            if points >= 2:
                scored.append((points, c["overall"] or 0, {**c, "matched": sorted(hits)}))
        scored.sort(key=lambda x: (-x[0], -x[1]))
        return [c for _, _, c in scored[:limit]]
