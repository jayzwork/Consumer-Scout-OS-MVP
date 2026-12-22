"""Database, repository, scoring, economics, validation, exports and seed integrity."""

from __future__ import annotations

import csv
import io
import re
import sqlite3
from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from scout import config, demo, exports, scoring, seed, workflows
from scout.ai.schemas import BUSINESS_FIELDS, THESIS_SECTIONS
from scout.db import REQUIRED_TABLES, Database
from scout.economics import EconomicsInputs, calculate, orders_from_repeat, sensitivity
from scout.models import CompanyIn, EvidenceIn, InteractionIn, PipelineIn, SignalIn, SourceIn, TrendIn
from scout.repository import DuplicateError, name_key


def company(name="Test Foods", **kw):
    return CompanyIn(**{"name": name, "category": "Food and beverage", **kw})


def signal(url="https://example.com/a", title="A headline", **kw):
    return SignalIn(**{"title": title, "publisher": "Example", "url": url, "category": "Food and beverage", **kw})


# -- database -----------------------------------------------------------------------------------
def test_database_initialises_all_tables(empty_repo):
    assert set(empty_repo.db.columns) >= REQUIRED_TABLES


def test_database_can_be_opened_twice(repo):
    again = Database(repo.db.path)
    assert again.scalar("SELECT COUNT(*) FROM companies") == 20


def test_sourced_evidence_needs_a_source_in_the_database(empty_repo):
    cid = empty_repo.add_company(company())
    with pytest.raises(sqlite3.IntegrityError):
        empty_repo.db.insert("evidence", {"ref": "X1", "company_id": cid, "claim": "Unsourced fact", "evidence_type": "verified_fact"})


def test_unknown_columns_are_rejected(empty_repo):
    with pytest.raises(ValueError):
        empty_repo.db.insert("companies", {"name": "x", "bad; DROP TABLE companies": 1})


def test_backup_and_restore(repo):
    backup = repo.db.backup_bytes()
    repo.delete_company(repo.companies()[0]["id"])
    assert len(repo.companies()) == 19
    repo.db.restore_bytes(backup)
    assert len(repo.companies()) == 20


@pytest.mark.parametrize("payload", [b"", b"not a database", b"SQLite format 3\x00" + b"\x00" * 200])
def test_bad_backup_is_rejected_and_data_survives(repo, payload):
    with pytest.raises(ValueError):
        repo.db.restore_bytes(payload)
    assert len(repo.companies()) == 20


# -- companies ----------------------------------------------------------------------------------
def test_company_crud(empty_repo):
    cid = empty_repo.add_company(company(website="testfoods.in", founding_year=2022))
    assert empty_repo.company(cid)["website"] == "https://testfoods.in"
    empty_repo.update_company(cid, company("Test Foods", description="Updated"))
    assert empty_repo.company(cid)["description"] == "Updated"
    empty_repo.delete_company(cid)
    assert empty_repo.company(cid) is None


def test_duplicate_companies_are_blocked(empty_repo):
    empty_repo.add_company(company("The Test Foods Pvt. Ltd.", website="https://www.testfoods.in/shop"))
    with pytest.raises(DuplicateError):
        empty_repo.add_company(company("Test Foods"))
    with pytest.raises(DuplicateError):
        empty_repo.add_company(company("Another name", website="https://testfoods.in"))


def test_name_key_keeps_non_latin_names_distinct():
    assert name_key("दूध") != name_key("घी")


def test_deleting_a_company_removes_dependants(repo, by_slug):
    cid = by_slug("protein-pantry")
    repo.delete_company(cid)
    for table in ("founders", "evidence", "theses", "opportunity_scores", "economics_scenarios", "metrics", "trend_companies"):
        assert repo.db.scalar(f"SELECT COUNT(*) FROM {table} WHERE company_id = ?", [cid]) == 0


def test_search_filter_and_sort(repo):
    assert {c["name"] for c in repo.companies("protein")} >= {"Protein Pantry", "SuperYou"}
    assert repo.companies("no-such-thing-xyz") == []
    assert repo.companies("100%_") == []  # LIKE wildcards are literal
    foods = repo.companies(categories=["Food and beverage"])
    assert foods and all(c["category"] == "Food and beverage" for c in foods)
    assert all(c["overall"] >= 70 for c in repo.companies(min_score=70))
    names = [c["name"].lower() for c in repo.companies(sort="Name")]
    assert names == sorted(names)
    scores = [c["overall"] for c in repo.companies(sort="Score")]
    assert scores == sorted(scores, reverse=True)


def test_search_by_founder(repo):
    founder = repo.db.one("SELECT f.name, c.name AS company FROM founders f JOIN companies c ON c.id = f.company_id LIMIT 1")
    assert founder["company"] in {c["name"] for c in repo.companies(founder["name"])}


# -- validation ---------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "bad",
    [
        {"name": "  "},
        {"category": "Mining"},
        {"website": "javascript:alert(1)"},
        {"founding_year": 1500},
        {"funding_stage": "Series Z"},
        {"surprise": 1},
    ],
)
def test_invalid_company_input(bad):
    with pytest.raises(ValidationError):
        company(**{"name": "ok", **bad})


def test_other_input_rules():
    tomorrow = date.today() + timedelta(days=1)
    with pytest.raises(ValidationError):
        SourceIn(title="t", publisher="p", url="https://a.com", published_date=tomorrow)
    with pytest.raises(ValidationError):
        EvidenceIn(claim="A sourced claim", evidence_type="verified_fact")
    with pytest.raises(ValidationError):
        InteractionIn(kind="Call", occurred_on=tomorrow, summary="Not yet happened")
    with pytest.raises(ValidationError):
        PipelineIn(stage="Won")
    with pytest.raises(ValidationError):
        signal(relevance=140)


# -- signals, trends, evidence, pipeline --------------------------------------------------------
def test_signal_deduplication_ignores_tracking_parameters(empty_repo):
    empty_repo.add_signal(signal("https://example.com/story?utm_source=x"))
    with pytest.raises(DuplicateError):
        empty_repo.add_signal(signal("https://example.com/story", "Different headline"))
    with pytest.raises(DuplicateError):
        empty_repo.add_signal(signal("https://example.com/other", "A headline"))


def test_trend_create_edit_link(empty_repo):
    trend = TrendIn(name="T", category="Wellness", momentum="Emerging", behaviour_change="People do something new")
    tid = empty_repo.save_trend(trend)
    with pytest.raises(DuplicateError):
        empty_repo.save_trend(trend)
    empty_repo.save_trend(trend.model_copy(update={"momentum": "Declining"}), tid)
    assert empty_repo.trends()[0]["momentum"] == "Declining"
    cid = empty_repo.add_company(company())
    empty_repo.link_company(tid, cid, "Because")
    assert empty_repo.trend_companies(tid)[0]["relevance"] == "Because"


def test_evidence_with_source(empty_repo):
    cid = empty_repo.add_company(company())
    source = SourceIn(title="S", publisher="P", url="https://example.com/x")
    empty_repo.add_evidence(EvidenceIn(claim="Revenue grew", evidence_type="source_supported", source=source), cid)
    item = empty_repo.evidence(cid)[0]
    assert item["source_url"] == "https://example.com/x" and item["ref"].startswith("U")


def test_pipeline_moves_and_logs(repo, by_slug):
    cid = by_slug("superyou")
    repo.save_pipeline(cid, PipelineIn(stage="Discovered", next_step="Call"))
    repo.move_stage(cid, "Diligence")
    row = next(p for p in repo.pipeline() if p["company_id"] == cid)
    assert (row["stage"], row["next_step"]) == ("Diligence", "Call")
    assert repo.activity(1)[0]["message"] == "Moved SuperYou from Discovered to Diligence"
    repo.add_interaction(cid, InteractionIn(kind="Call", occurred_on=date.today(), summary="Spoke about margins"))
    assert len(repo.interactions(cid)) == 1
    repo.remove_from_pipeline(cid)
    assert cid not in {p["company_id"] for p in repo.pipeline()}


def test_kpis_match_the_records(repo):
    k = repo.kpis()
    assert k["companies"] == len(repo.companies())
    assert k["trends"] == sum(t["momentum"] in ("Emerging", "Accelerating") for t in repo.trends())
    assert k["opportunities"] == len(repo.companies(fits=config.STAGE_FIT[:2], min_score=config.OPPORTUNITY_THRESHOLD))
    assert k["evaluating"] == sum(p["stage"] in config.ACTIVE_STAGES for p in repo.pipeline())


# -- scoring ------------------------------------------------------------------------------------
def test_score_weights_and_bounds():
    assert sum(w for _, w, _ in scoring.DIMENSIONS.values()) == 100
    assert scoring.overall(dict.fromkeys(scoring.DIMENSIONS, 10)) == 100
    assert scoring.overall(dict.fromkeys(scoring.DIMENSIONS, 0)) == 0
    one = {**dict.fromkeys(scoring.DIMENSIONS, 0), "consumer_relevance": 5}
    assert scoring.overall(one) == 10


def test_score_rejects_bad_input():
    with pytest.raises(ValueError):
        scoring.overall({"consumer_relevance": 5})
    with pytest.raises(ValueError):
        scoring.overall(dict.fromkeys(scoring.DIMENSIONS, 11))


def test_confidence_rules():
    fact, said, guess = ({"evidence_type": t} for t in ("verified_fact", "source_supported", "interpretation"))
    assert scoring.confidence([fact, fact, said, said], 3) == "High"
    assert scoring.confidence([fact, fact, said, said], 4) == "Medium"
    assert scoring.confidence([fact, said]) == "Medium"
    assert scoring.confidence([guess] * 20) == "Low"


def test_manual_score_keeps_history(repo, by_slug):
    cid = by_slug("phab")
    dims = {k: {"score": 4, "reasoning": "", "evidence_refs": []} for k in scoring.DIMENSIONS}
    repo.save_score(cid, dims, [], "user", "Test")
    assert repo.company(cid)["overall"] == 40
    assert len(repo.score_history(cid)) == 2


# -- economics (expected values worked out by hand) ---------------------------------------------
def test_economics_by_hand():
    r = calculate(EconomicsInputs(aov=450, gross_margin_pct=45, variable_cost_per_order=110, cac=350, orders_per_customer=5))
    assert r.contribution_per_order == pytest.approx(92.5)
    assert r.revenue_ltv == 2250
    assert r.gross_profit_ltv == pytest.approx(1012.5)
    assert r.contribution_ltv == pytest.approx(462.5)
    assert r.ltv_to_cac == pytest.approx(1.3214, abs=1e-4)
    assert r.orders_to_payback == 4
    assert r.payback_months == pytest.approx(7.2)
    assert r.pays_back_in_period


def test_economics_edge_cases():
    loss = calculate(EconomicsInputs(aov=100, gross_margin_pct=20, variable_cost_per_order=50, cac=100))
    assert loss.contribution_per_order == -30 and loss.orders_to_payback is None and not loss.pays_back_in_period
    free = calculate(EconomicsInputs(aov=100, gross_margin_pct=50, variable_cost_per_order=0, cac=0))
    assert free.ltv_to_cac is None and free.payback_months == 0
    with pytest.raises(ValidationError):
        EconomicsInputs(aov=0, gross_margin_pct=50, variable_cost_per_order=0, cac=0)


def test_repeat_rate_orders():
    assert orders_from_repeat(50, 3) == pytest.approx(1.75)
    assert orders_from_repeat(0, 12) == 1
    assert orders_from_repeat(100, 12) == 12


def test_sensitivity_centre_matches_result():
    i = EconomicsInputs(aov=500, gross_margin_pct=50, variable_cost_per_order=50, cac=400, orders_per_customer=4)
    assert sensitivity(i, [400], [4])[0][0] == calculate(i).ltv_to_cac


# -- seed integrity -----------------------------------------------------------------------------
def test_seed_meets_the_brief(repo):
    companies = repo.companies()
    assert 15 <= len(companies) <= 20 and len(repo.trends()) >= 5
    theses = repo.current_theses()
    assert len(theses) == 3 and len({t["category"] for t in theses}) == 3
    assert all(c["overall"] is not None for c in companies)
    assert repo.interactions(companies[0]["id"]) == []
    assert repo.db.scalar("SELECT COUNT(*) FROM interactions") == 0  # no invented founder contact


def test_seed_references_resolve_and_are_not_overstated(repo):
    ledger = {e["ref"]: e["evidence_type"] for e in repo.evidence()}
    seen = 0

    def walk(node):
        nonlocal seen
        if isinstance(node, dict):
            refs = node.get("refs", node.get("evidence_refs"))
            if isinstance(refs, list):
                seen += len(refs)
                assert set(refs) <= set(ledger), refs
                kinds = {ledger[r] for r in refs}
                if node.get("type") == "verified_fact":
                    assert "verified_fact" in kinds, node
                if node.get("type") == "source_supported":
                    assert kinds & {"verified_fact", "source_supported"}, node
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk([t["content"] for t in repo.current_theses()])
    walk([repo.challenge(t["id"])["content"] for t in repo.current_theses()])
    walk([[c["dimensions"], c["business_analysis"]] for c in repo.companies()])
    walk([r["output"] for r in repo.db.query("SELECT * FROM engine_runs")])
    assert seen > 200


def test_seed_theses_are_complete_and_balanced(repo):
    for t in repo.current_theses():
        assert list(t["content"]) == list(THESIS_SECTIONS)
        directions = {e["direction"] for e in repo.evidence(t["company_id"])}
        assert {"supports", "challenges"} <= directions
        assert set(repo.company(t["company_id"])["business_analysis"]) == set(BUSINESS_FIELDS)


def test_seed_sources_are_real_links_with_dates_not_in_the_future(repo):
    for s in repo.sources():
        assert re.match(r"https?://[^/]+\.[a-z]+/", s["url"])
        assert s["published_date"] is None or s["published_date"] <= s["retrieved_date"]


def test_reset_restores_the_seed(repo):
    repo.add_company(company())
    seed.reset(repo.db)
    assert len(repo.companies()) == 20
    assert repo.db.scalar("SELECT COUNT(*) FROM activity") == 1


def test_emptied_database_is_not_reseeded(repo):
    for c in repo.companies():
        repo.delete_company(c["id"])
    seed.ensure_ready(repo.db)
    assert repo.companies() == []


def test_live_signals_file(repo):
    config.LIVE_SIGNALS_PATH.write_text(
        '[{"title":"Live item","publisher":"P","url":"https://example.com/live","category":"Consumer internet",'
        '"retrieved_date":"2026-12-22","published_date":null},{"title":"broken"},5]'
    )
    assert seed.load_live_signals(repo.db) == 1
    assert seed.load_live_signals(repo.db) == 0


# -- demo and offline workflows -----------------------------------------------------------------
def test_demo_data_is_complete(repo):
    d = demo.load(repo)
    assert len(demo.STEPS) == 11 and len(d.signals) >= 3 and len(d.compare) == 3
    assert all(s["url"].startswith("http") for s in d.signals)
    assert d.focus["pipeline_stage"] is None  # the demo ends by adding it


def test_demo_handles_deleted_records(repo, by_slug):
    repo.delete_company(by_slug("phab"))
    assert demo.load(repo) is None


def test_template_thesis_works_for_every_company(repo):
    for c in repo.companies():
        conclusion, _, content = workflows.template_thesis(repo, c["id"])
        assert conclusion in config.CONCLUSIONS and list(content) == list(THESIS_SECTIONS)


def test_company_matching_only_returns_tracked_companies(repo):
    found = repo.match_companies("Urban consumers want affordable protein food")
    assert "Protein Pantry" in {c["name"] for c in found}
    assert repo.match_companies("nuclear submarine engineering") == []


# -- exports ------------------------------------------------------------------------------------
def rows(data: bytes) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def test_csv_exports(repo):
    assert len(rows(exports.companies_csv(repo))) == 20
    assert len(rows(exports.trends_csv(repo))) == len(repo.trends())
    assert len(rows(exports.pipeline_csv(repo))) == len(repo.pipeline())
    assert len(rows(exports.signals_csv(repo))) == len(repo.signals())
    radar = rows(exports.radar_csv(repo.companies(min_score=70)))
    assert radar and all(float(r["Preliminary score /100"]) >= 70 for r in radar)


def test_exports_keep_evidence_cited_from_other_records(repo, by_slug):
    memo = exports.memo_data(repo, repo.theses(by_slug("protein-pantry"))[0])
    assert {"FA3", "GL1", "T03"} <= {e["ref"] for e in memo["evidence"]}


def test_csv_neutralises_formulas(empty_repo):
    empty_repo.add_company(company('=HYPERLINK("http://evil","x")'))
    assert not rows(exports.companies_csv(empty_repo))[0]["Company"].startswith("=")


def test_thesis_exports(repo):
    for t in repo.current_theses():
        text = exports.thesis_markdown(repo, t)
        assert all(title in text for title in THESIS_SECTIONS.values())
        assert t["conclusion"] in text and "https://" in text
        assert exports.thesis_pdf(repo, t).startswith(b"%PDF")


def test_pdf_survives_awkward_text(empty_repo):
    cid = empty_repo.add_company(company("A <b>& Co", description="₹5 → 10% & <script>"))
    tid = empty_repo.save_thesis(cid, *workflows.template_thesis(empty_repo, cid), "template")
    assert exports.thesis_pdf(empty_repo, empty_repo.db.get("theses", tid)).startswith(b"%PDF")
