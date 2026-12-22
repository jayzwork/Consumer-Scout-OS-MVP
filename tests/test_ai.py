"""AI service behaviour against a local stand-in for the Claude API. No test contacts the real service."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import anthropic
import pytest

from scout import scoring, workflows
from scout.ai import schemas
from scout.ai.service import TASKS, AIError, AIService, AIUnavailable, ground, is_configured


class FakeClaude:
    """Speaks the streaming Messages protocol over HTTP, so the real SDK code path is exercised."""

    def __init__(self):
        self.requests, self.reply, self.stop, self.status = [], {}, "end_turn", 200
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.requests.append((self.path, dict(self.headers), body))
                if outer.status != 200:
                    payload = json.dumps({"type": "error", "error": {"type": "x", "message": "secret detail"}}).encode()
                    self.send_response(outer.status)
                    self.send_header("content-type", "application/json")
                    self.send_header("content-length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    return
                text = outer.reply if isinstance(outer.reply, str) else json.dumps(outer.reply)
                message = {
                    "id": "m1",
                    "type": "message",
                    "role": "assistant",
                    "model": body["model"],
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 1000, "output_tokens": 1},
                }
                events = [
                    {"type": "message_start", "message": message},
                    {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
                    {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}},
                    {"type": "content_block_stop", "index": 0},
                    {"type": "message_delta", "delta": {"stop_reason": outer.stop, "stop_sequence": None}, "usage": {"output_tokens": 500}},
                    {"type": "message_stop"},
                ]
                self.send_response(200)
                self.send_header("content-type", "text/event-stream")
                self.end_headers()
                for e in events:
                    self.wfile.write(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode())

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.client = anthropic.Anthropic(api_key="test-key", base_url=f"http://127.0.0.1:{self.server.server_port}", max_retries=0)


@pytest.fixture
def fake():
    f = FakeClaude()
    yield f
    f.server.shutdown()


def score_reply(ref="PP1", value=7):
    return {
        "dimensions": [{"key": k, "score": value, "reasoning": "Because", "refs": [ref]} for k in scoring.DIMENSIONS],
        "missing_information": ["Repeat rate"],
    }


def thesis_reply():
    claim = {"text": "Raised a seed round", "type": "verified_fact", "refs": ["PP1", "NOPE9"]}
    return {
        "sections": [{"key": k, "narrative": "Text", "claims": [claim]} for k in schemas.THESIS_SECTIONS],
        "conclusion": "Monitor",
        "conclusion_rationale": "Thin evidence",
    }


def test_missing_key(repo, by_slug):
    assert not is_configured()
    request = workflows.company_request(repo, "scoring", by_slug("protein-pantry"))
    with pytest.raises(AIUnavailable, match="ANTHROPIC_API_KEY"):
        request.run(AIService(repo.db))


def test_scoring_round_trip(repo, by_slug, fake):
    cid = by_slug("protein-pantry")
    fake.reply = score_reply()
    result = workflows.company_request(repo, "scoring", cid).run(AIService(repo.db, fake.client))
    workflows.save_score(repo, cid, result.output)
    assert repo.company(cid)["overall"] == 70 and repo.company(cid)["score_origin"] == "ai"
    assert result.cost_usd == pytest.approx((1000 * 4 + 500 * 20) / 1e6)
    body = fake.requests[0][2]
    assert body["model"] == "claude-opus-5-6" and body["output_config"]["format"]["type"] == "json_schema"
    assert "Kuku" not in body["messages"][0]["content"]  # only this company's records are sent


def test_identical_request_is_cached_unless_regenerated(repo, by_slug, fake):
    fake.reply = score_reply()
    service, request = AIService(repo.db, fake.client), workflows.company_request(repo, "scoring", by_slug("phab"))
    assert not request.run(service).cached
    assert request.run(service).cached
    assert len(fake.requests) == 1
    assert not request.run(service, use_cache=False).cached
    assert len(fake.requests) == 2
    assert service.usage_summary()["calls"] == 2


def test_thesis_is_grounded_and_stored(repo, by_slug, fake):
    cid = by_slug("protein-pantry")
    fake.reply = thesis_reply()
    result = workflows.company_request(repo, "thesis", cid).run(AIService(repo.db, fake.client))
    assert result.adjustments > 0
    workflows.save_thesis(repo, cid, result.output)
    latest = repo.theses(cid)[0]
    claim = latest["content"]["executive_summary"]["claims"][0]
    assert latest["version"] == 2 and latest["origin"] == "ai"
    assert claim["refs"] == ["PP1"] and claim["type"] == "source_supported"  # PP1 is a press report, not a filing


@pytest.mark.parametrize("reply", ["not json", {"wrong": 1}, {"dimensions": [], "missing_information": []}, score_reply(value="high")])
def test_invalid_output_is_never_saved(repo, by_slug, fake, reply):
    fake.reply = reply
    with pytest.raises(AIError):
        workflows.company_request(repo, "scoring", by_slug("phab")).run(AIService(repo.db, fake.client))
    assert repo.db.one("SELECT status FROM ai_runs")["status"] == "invalid_output"


@pytest.mark.parametrize("stop", ["refusal", "max_tokens", "schema_enforcement_failed", "pause_turn"])
def test_unfinished_answers_are_rejected(repo, by_slug, fake, stop):
    fake.reply, fake.stop = score_reply(), stop
    with pytest.raises(AIError):
        workflows.company_request(repo, "scoring", by_slug("phab")).run(AIService(repo.db, fake.client))


@pytest.mark.parametrize("status", [400, 401, 403, 404, 429, 500, 529])
def test_api_errors_become_safe_messages(repo, by_slug, fake, status, caplog):
    fake.status = status
    with pytest.raises(AIError) as error:
        workflows.company_request(repo, "scoring", by_slug("phab")).run(AIService(repo.db, fake.client))
    assert "secret detail" not in str(error.value) and "test-key" not in caplog.text


def test_connection_failure(repo, by_slug):
    client = anthropic.Anthropic(api_key="test-key", base_url="http://127.0.0.1:9", max_retries=0)
    with pytest.raises(AIError, match="Could not reach"):
        workflows.company_request(repo, "scoring", by_slug("phab")).run(AIService(repo.db, client))


def test_grounding_rules():
    out, changes = ground(
        {
            "companies": [{"company_id": 1, "refs": ["A1"]}, {"company_id": 99, "refs": []}],
            "claims": [{"text": "See https://made-up.example", "type": "verified_fact", "refs": ["ZZ"]}],
        },
        {"A1": "source_supported"},
        {1},
    )
    assert [c["company_id"] for c in out["companies"]] == [1]
    assert out["claims"][0]["type"] == "interpretation" and "http" not in out["claims"][0]["text"]
    assert changes == 4


def test_every_task_has_a_working_request(repo, by_slug):
    cid = by_slug("protein-pantry")
    thesis, signal = repo.theses(cid)[0], repo.signals()[0]
    some = repo.companies()[:3]
    requests = [
        workflows.company_request(repo, t, cid) for t in ("company_research", "business_model", "thesis", "founder_questions", "scoring")
    ]
    requests += [
        workflows.challenge_request(repo, thesis),
        workflows.economics_request("X", {"aov": 1}, {"ltv": 1}),
        workflows.signal_request(repo, signal),
        workflows.trends_request(repo, repo.signals(limit=5)),
        workflows.candidates_request(repo, "engine", "Observation", some),
        workflows.candidates_request(repo, "relevance", "Observation", some),
    ]
    assert {r.task for r in requests} == set(TASKS)
    assert all(0 < r.cost() < 1 and "http" not in r.research_file for r in requests)
    for spec in TASKS.values():
        anthropic.transform_schema(spec.schema)


def test_challenge_and_revision_send_cited_evidence(repo, by_slug, fake):
    thesis = repo.theses(by_slug("protein-pantry"))[0]
    for request in (workflows.challenge_request(repo, thesis), workflows.revision_request(repo, thesis, "Be stricter")):
        assert {"PP1", "FA3", "T03"} <= set(request.refs)
    item = {"area": "Retention", "severity": "High", "challenge": "c", "type": "source_supported", "refs": ["FA3"], "resolving_test": "t"}
    fake.reply = {"verdict": "v", "challenges": [item], "kill_criteria": ["k"], "suggested_conclusion": "Pass"}
    result = workflows.challenge_request(repo, thesis).run(AIService(repo.db, fake.client))
    repo.save_challenge(thesis["id"], result.output, "ai")
    assert repo.challenge(thesis["id"])["content"]["challenges"][0]["refs"] == ["FA3"]


def test_engine_run_and_trend(repo, by_slug, fake):
    source = repo.db.one("SELECT output FROM engine_runs")["output"]
    fake.reply = {
        **source,
        "title": "A new theme",
        "companies": source["companies"] + [{"company_id": 9999, "fit": "Direct", "reason": "x", "refs": []}],
    }
    companies = repo.match_companies("protein food")
    result = workflows.candidates_request(repo, "engine", "Observation", companies).run(AIService(repo.db, fake.client))
    assert {c["company_id"] for c in result.output["companies"]} <= {c["id"] for c in companies}
    run_id = workflows.save_engine_run(repo, "Observation", result.output)
    trend_id = workflows.trend_from_engine(repo, repo.db.get("engine_runs", run_id), "Wellness", "Emerging")
    assert repo.db.get("trends", trend_id)["name"] == "A new theme"


def test_signal_trend_and_note_storage(repo, fake):
    signal = repo.signals()[0]
    workflows.save_signal_analysis(
        repo, signal["id"], {"related_trend_id": 12345, "why_it_matters": "New", "relevance": 55, "category": "Nope"}
    )
    saved = repo.db.get("signals", signal["id"])
    assert saved["why_it_matters"] == "New" and saved["trend_id"] == signal["trend_id"] and saved["category"] == signal["category"]
    draft = {
        "name": "Draft",
        "category": "Wellness",
        "momentum": "Emerging",
        "momentum_rationale": "r",
        "behaviour_change": "People change habits",
        "drivers": ["a"],
        "segment": "s",
        "market_implications": "m",
        "business_models": ["b"],
        "investment_implications": "i",
        "supporting_signal_ids": [signal["id"], 777],
        "challenging_view": "Maybe not",
    }
    tid = workflows.save_trend_draft(repo, draft, {signal["id"]})
    assert repo.evidence(trend_id=tid)[0]["direction"] == "challenges"
    assert "Established" in workflows.brief_as_text(
        {
            "summary": "s",
            "what_is_established": [{"text": "t", "refs": ["A"]}],
            "what_is_claimed_only": [],
            "contradictions": [],
            "gaps": [],
            "next_research_steps": [],
        }
    )


def test_ai_buttons_save_results_in_the_app(fake, monkeypatch):
    """Clicks the real Streamlit buttons with the stand-in API behind them."""
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    from scout import config
    from scout.db import Database
    from scout.repository import Repository
    from scout.ui import components

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(components, "service", lambda r: AIService(r.db, fake.client))
    components._shared_db.clear()
    app = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=60).run()
    r = Repository(Database(config.db_path()))
    cid = r.db.scalar("SELECT id FROM companies WHERE slug = 'protein-pantry'")
    app.session_state["company_id"] = cid

    def click(key):
        next(b for b in app.button if b.key == key).click().run()
        assert not app.exception

    fake.reply = thesis_reply()
    app.switch_page("views/thesis.py").run()
    click("th_rev")
    assert r.theses(cid)[0]["origin"] == "ai" and r.theses(cid)[0]["version"] == 2

    fake.reply = {"fields": [{"key": k, "text": "New text", "type": "interpretation", "refs": []} for k in schemas.BUSINESS_FIELDS]}
    app.switch_page("views/companies.py").run()
    click("bm")
    assert r.company(cid)["business_analysis"]["inventory"]["text"] == "New text"

    fake.reply = "broken"
    click("brief")
    assert "did not pass validation" in app.error[0].value and r.notes(cid) == []
    assert app.session_state["ai_calls"] == 2  # only completed calls count towards the session limit
