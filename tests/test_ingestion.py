"""Feed parsing, filtering, safety checks and the scheduled script. No test uses the network."""

from __future__ import annotations

import json
import socket
from datetime import date

import pytest

from scout import config, ingestion
from scout.ingestion import FEEDS, RawSignal, RSSSource, SourceError, assert_public, classify, clean_text, ingest
from scripts import refresh_signals

FEED = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
<item><title>D2C protein snack brand raises Rs 50 Cr</title><link>https://example.com/one?utm_source=rss</link>
<description>&lt;p&gt;A &lt;b&gt;consumer&lt;/b&gt; brand&lt;script&gt;x&lt;/script&gt;&lt;/p&gt;</description>
<pubDate>Mon, 21 Dec 2026 10:00:00 +0530</pubDate></item>
<item><title>Bad link</title><link>javascript:alert(1)</link></item></channel></rss>"""


class Fixed:
    name = "Fixed"

    def __init__(self, items=None, error=None):
        self.items, self.error = items or [], error

    def fetch(self):
        if self.error:
            raise SourceError(self.error)
        return self.items


def item(title="D2C protein snack brand grows with quick commerce shoppers", url="https://example.com/1", published=date(2026, 12, 21)):
    return RawSignal(title, url, "Fixed", "Consumer brand", published)


def test_feed_parsing():
    items = RSSSource("Example", "https://example.com/feed").parse(FEED)
    assert len(items) == 1
    assert items[0].published == date(2026, 12, 21) and "<" not in items[0].excerpt


def test_empty_feed_is_an_error():
    with pytest.raises(SourceError):
        RSSSource("Example", "https://example.com/feed").parse(b"<html></html>")


def test_text_is_shortened_and_stripped():
    assert "<" not in clean_text("<p>Hello <b>there</b></p>")
    assert len(clean_text("word " * 500)) <= ingestion.EXCERPT_CHARS + 1


def test_classification():
    category, relevance = classify("Skincare D2C brand opens stores", "")
    assert category == "Beauty and personal care" and relevance >= ingestion.MIN_RELEVANCE
    assert classify("Enterprise SaaS firm hires a CFO", "")[1] < ingestion.MIN_RELEVANCE


def test_ingest_counts_and_provenance(empty_repo):
    adapters = [
        Fixed([item(), item("Enterprise SaaS firm hires a CFO", "https://example.com/2")]),
        Fixed(error="the site could not be reached"),
    ]
    first, second = ingest(empty_repo, adapters), ingest(empty_repo, adapters)
    assert (first.added, first.filtered, len(first.errors)) == (1, 1, 1)
    assert (second.added, second.duplicates) == (0, 1)
    stored = empty_repo.signals()[0]
    assert stored["origin"] == "rss" and stored["published_date"] == "2026-12-21"
    assert stored["retrieved_date"] == date.today().isoformat() and stored["access_level"] == "rss_entry"


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.5", "169.254.169.254", "::1"])
def test_private_addresses_are_refused(monkeypatch, address):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", (address, 443))])
    with pytest.raises(SourceError):
        assert_public("https://innocent.example/feed")


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://example.com/x"])
def test_other_schemes_are_refused(url):
    with pytest.raises((SourceError, ValueError)):
        assert_public(url)


def test_robots_txt_is_respected(monkeypatch):
    monkeypatch.setattr(ingestion, "safe_get", lambda url: b"User-agent: *\nDisallow: /feed")
    assert not ingestion.robots_allows("https://example.com/feed")
    assert ingestion.robots_allows("https://example.com/other")
    with pytest.raises(SourceError, match="robots"):
        RSSSource("Example", "https://example.com/feed").fetch()


def test_scheduled_script_writes_a_file_the_app_can_load(monkeypatch, repo):
    monkeypatch.setattr(
        refresh_signals,
        "RSSSource",
        lambda name, url: Fixed([item(url=f"https://example.com/{name}", title=f"{name} consumer brand protein")]),
    )
    assert refresh_signals.main() == 0
    saved = json.loads(config.LIVE_SIGNALS_PATH.read_text())
    assert len(saved) == len(FEEDS)
    from scout.seed import load_live_signals

    assert load_live_signals(repo.db) == len(FEEDS)


def test_scheduled_script_keeps_the_old_file_when_feeds_fail(monkeypatch):
    config.LIVE_SIGNALS_PATH.write_text("[]")
    monkeypatch.setattr(refresh_signals, "RSSSource", lambda name, url: Fixed(error="down"))
    assert refresh_signals.main() == 1
    assert config.LIVE_SIGNALS_PATH.read_text() == "[]"
