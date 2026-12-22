"""Runs the real Streamlit pages without a browser and clicks through the main workflows."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from scout import config
from scout.db import Database
from scout.repository import Repository
from scout.ui import components

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["home", "demo", "engine", "overview", "radar", "trends", "companies", "thesis", "pipeline", "settings"]


@pytest.fixture
def app():
    components._shared_db.clear()
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.run()
    assert not at.exception
    return at


def open_page(at: AppTest, name: str) -> AppTest:
    at.switch_page(f"views/{name}.py").run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def click(at: AppTest, label: str = "", key: str = "") -> AppTest:
    button = next(b for b in at.button if (b.key == key if key else b.label == label))
    button.click().run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def data() -> Repository:
    return Repository(Database(config.db_path()))


@pytest.mark.parametrize("page", PAGES)
def test_every_page_loads_without_a_key(app, page):
    open_page(app, page)
    assert not app.error


@pytest.mark.parametrize("page", ["engine", "overview", "radar", "trends", "companies", "thesis", "pipeline", "settings"])
def test_every_page_survives_an_empty_database(app, page):
    r = data()
    r.db.wipe()
    r.db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('seeded_at', 'x')")
    open_page(app, page)


def test_guided_demo_ends_in_the_pipeline(app):
    click(app, "Start the guided demo")
    assert app.title[0].value == "Guided Demo"
    assert app.session_state["demo_mode"] is True
    for step in range(10):
        assert app.header[0].value.startswith(f"{step + 1}. ")
        click(app, key="next_top")
    click(app, "Add Protein Pantry to the pipeline")
    row = next(p for p in data().pipeline() if p["name"] == "Protein Pantry")
    assert row["stage"] == "Priority Watchlist"
    assert data().db.scalar("SELECT COUNT(*) FROM ai_runs") == 0
    click(app, "Open the pipeline")
    assert app.title[0].value == "Founder Pipeline"


def test_overview_links_open_their_records(app):
    open_page(app, "overview")
    for key, title in (
        ("kpi_companies", "Opportunity Radar"),
        ("kpi_trends", "Consumer Trends"),
        ("kpi_opportunities", "Opportunity Radar"),
        ("kpi_evaluating", "Founder Pipeline"),
        ("kpi_conviction", "Investment Thesis"),
        ("kpi_new_signals", "Opportunity Radar"),
    ):
        open_page(app, "overview")
        click(app, key=key)
        assert app.title[0].value == title
    open_page(app, "overview")
    first = next(b for b in app.button if b.key.startswith("o_"))
    click(app, key=first.key)
    assert app.title[0].value == "Company Research" and app.header[0].value == first.label


def test_radar_views_and_filters(app):
    open_page(app, "radar")
    app.text_input(key="f_search").set_value("frozen").run()
    assert list(app.dataframe[0].value["Company"]) == ["Protein Pantry"]
    for view in ("Signals", "Reported economics", "Add", "How scoring works", "Companies"):
        app.segmented_control(key="radar_view").set_value(view).run()
        assert not app.exception


def test_add_a_company_then_reject_a_duplicate(app):
    open_page(app, "radar")
    app.segmented_control(key="radar_view").set_value("Add").run()
    app.text_input[0].set_value("Zebra Snacks")
    click(app, "Save company")
    assert app.title[0].value == "Company Research" and app.header[0].value == "Zebra Snacks"
    open_page(app, "radar")
    app.segmented_control(key="radar_view").set_value("Add").run()
    app.text_input[0].set_value("zebra snacks pvt ltd")
    click(app, "Save company")
    assert "already tracked" in app.error[0].value


def test_economics_calculator_updates(app):
    r = data()
    cid = r.db.scalar("SELECT id FROM companies WHERE slug = 'protein-pantry'")
    app.session_state["company_id"] = cid
    open_page(app, "companies")
    html = lambda: " ".join(h.proto.body for h in app.get("html"))
    assert "1.3×" in html()
    next(n for n in app.number_input if n.label.startswith("Customer acquisition")).set_value(925.0).run()
    assert "0.5×" in html()


def test_thesis_draft_and_manual_revision(app):
    r = data()
    cid = r.db.scalar("SELECT id FROM companies WHERE slug = 'snitch'")
    app.session_state["company_id"] = cid
    open_page(app, "thesis")
    click(app, "Create a working draft without AI")
    assert r.theses(cid)[0]["origin"] == "template"
    click(app, "Save new version")
    assert [t["version"] for t in r.theses(cid)] == [2, 1]


def test_adding_to_the_pipeline_from_a_company(app):
    r = data()
    app.session_state["company_id"] = r.db.scalar("SELECT id FROM companies WHERE slug = 'superyou'")
    open_page(app, "companies")
    click(app, "Add to pipeline")
    assert "SuperYou" in {p["name"] for p in r.pipeline()}
    open_page(app, "pipeline")
    for view in ("Table", "Activity log", "Board"):
        app.segmented_control(key="pipe_view").set_value(view).run()
        assert not app.exception


def test_engine_offline_view(app):
    open_page(app, "engine")
    app.text_area[0].set_value("People want affordable skincare with proven ingredients").run()
    assert not app.exception
    assert "Working view without AI" in [h.value for h in app.header]


def test_ai_controls_follow_configuration(app, monkeypatch):
    labels = lambda: {b.label for b in app.button}
    open_page(app, "engine")
    assert "Develop this opportunity" not in labels()  # no dead button without a key
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    app.run()
    assert "Develop this opportunity" in labels()
    monkeypatch.setenv("SCOUT_AI_PASSCODE", "open sesame")
    app.run()
    assert "Develop this opportunity" not in labels()
    open_page(app, "settings")
    app.text_input[0].set_value("wrong")
    click(app, "Unlock")
    assert "not correct" in app.error[0].value
    app.text_input[0].set_value("open sesame")
    click(app, "Unlock")
    open_page(app, "engine")
    assert "Develop this opportunity" in labels()
    app.toggle(key="demo_toggle").set_value(True).run()
    assert "Develop this opportunity" not in labels()
    assert "test-key" not in str(app)


def test_public_demo_sessions_are_isolated(monkeypatch):
    monkeypatch.setenv("SCOUT_PUBLIC_DEMO", "true")
    one = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    two = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    first, second = one.session_state["session_db"], two.session_state["session_db"]
    assert first.path != second.path
    Repository(first).delete_company(1)
    assert len(Repository(second).companies()) == 20


def test_stored_text_is_escaped(app):
    r = data()
    cid = r.db.scalar("SELECT id FROM companies WHERE slug = 'phab'")
    r.db.update("companies", cid, {"description": "<img src=x onerror=alert(1)>"})
    app.session_state["company_id"] = cid
    open_page(app, "companies")
    assert "<img src=x" not in " ".join(h.proto.body for h in app.get("html"))
