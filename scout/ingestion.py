"""Signal ingestion from public RSS feeds.

Rules applied to every source: read robots.txt first, identify the client, keep to one request per second per host,
store only the headline, a short excerpt, the date and the link. No page scraping, no logins, no paywalled text.
To support another kind of source, add a class with a `fetch()` method that yields `RawSignal` items.
"""

from __future__ import annotations

import html
import ipaddress
import re
import socket
import time
import urllib.robotparser
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Protocol
from urllib.parse import urljoin, urlsplit

import feedparser
import requests

from .models import SignalIn, clean_url
from .repository import DuplicateError, Repository

USER_AGENT = "ConsumerScoutOS/1.0 (RSS reader)"
TIMEOUT = 15
MAX_BYTES = 6_000_000
EXCERPT_CHARS = 280
MIN_RELEVANCE = 40


@dataclass(frozen=True)
class RawSignal:
    title: str
    url: str
    publisher: str
    excerpt: str
    published: date | None


class SourceAdapter(Protocol):
    name: str

    def fetch(self) -> list[RawSignal]: ...


@dataclass
class IngestReport:
    added: int = 0
    duplicates: int = 0
    filtered: int = 0
    errors: list[str] = field(default_factory=list)


class SourceError(Exception):
    """A source could not be read; the message is safe to show."""


FEEDS: list[dict[str, str]] = [
    {"name": "Entrackr", "url": "https://entrackr.com/rss", "kind": "Startup funding and filings"},
    {"name": "Inc42", "url": "https://inc42.com/feed/", "kind": "Startup and industry news"},
    {"name": "YourStory", "url": "https://yourstory.com/feed", "kind": "Founder and startup stories"},
]

# Keyword rules decide category and relevance. They are deliberately simple, visible and testable.
CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "Commerce and quick commerce",
        (
            "quick commerce",
            "dark store",
            "blinkit",
            "zepto",
            "instamart",
            "10-minute",
            "10 minute",
            "instant delivery",
            "ecommerce",
            "e-commerce",
            "marketplace",
            "flipkart",
            "meesho",
            "swiggy",
            "zomato",
        ),
    ),
    (
        "Beauty and personal care",
        ("beauty", "skincare", "skin care", "haircare", "cosmetic", "personal care", "makeup", "fragrance", "grooming"),
    ),
    (
        "Food and beverage",
        (
            "food",
            "snack",
            "beverage",
            "protein",
            "coffee",
            "nutrition brand",
            "restaurant",
            "dairy",
            "tiffin",
            "cafe",
            "qsr",
            "cloud kitchen",
        ),
    ),
    (
        "Fashion and lifestyle",
        ("fashion", "apparel", "jewellery", "jewelry", "footwear", "sneaker", "athleisure", "lab-grown", "clothing", "luggage", "eyewear"),
    ),
    (
        "Health and wellness",
        (
            "wellness",
            "supplement",
            "nutraceutical",
            "fitness",
            "hair loss",
            "women's health",
            "period care",
            "mental health",
            "sleep",
            "healthtech",
        ),
    ),
    ("Consumer fintech", ("wealthtech", "fixed deposit", "upi", "consumer lending", "savings", "neobank", "personal finance", "insurtech")),
    ("Consumer technology", ("wearable", "smart ring", "consumer electronics", "appliance", "smart home", "gadget")),
    ("New-age retail", ("offline store", "omnichannel", "retail expansion", "experience centre", "kirana", "retail chain")),
    (
        "Consumer internet",
        (
            "consumer internet",
            "microdrama",
            "content platform",
            "home services",
            "creator",
            "gaming",
            "social app",
            "dating",
            "travel app",
            "edtech",
            "short video",
            "astrology",
        ),
    ),
]
STRONG = ("d2c", "consumer", "brand", "quick commerce", "shoppers", "households", "gen z", "retail", "repeat", "premium")
EXCLUDE = (
    "deeptech",
    "saas",
    "b2b",
    "semiconductor",
    "spacetech",
    "drone",
    "defence",
    "satellite",
    "enterprise software",
    "sponsored",
    "webinar",
    "horoscope",
    "books that",
    "ways to",
    "layoffs at",
    "shareholding pattern",
    "webstory",
)


def _has(text: str, term: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?:s|es)?(?![a-z0-9])", text) is not None


def classify(title: str, excerpt: str) -> tuple[str, int]:
    """Return (category, relevance 0-100). Title matches count for more than excerpt matches."""
    head, body = title.lower(), excerpt.lower()
    best, best_points = "Consumer internet", 0
    for category, terms in CATEGORY_RULES:
        points = sum(3 if _has(head, t) else 1 if _has(body, t) else 0 for t in terms)
        if points > best_points:
            best, best_points = category, points
    strong = sum(2 if _has(head, t) else 1 if _has(body, t) else 0 for t in STRONG)
    penalty = sum(3 if _has(head, t) else 1 if _has(body, t) else 0 for t in EXCLUDE)
    if best_points == 0:
        return best, max(0, min(35, strong * 8 - penalty * 10))
    return best, max(0, min(100, 25 + best_points * 9 + strong * 5 - penalty * 15))


def clean_text(value: str, limit: int = EXCERPT_CHARS) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(value or "")))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0].rstrip(",;:.") + "…"


def assert_public(url: str) -> str:
    """Block feeds that point at private or local network addresses."""
    url = clean_url(url)
    host = urlsplit(url).hostname or ""
    if host == "localhost" or host.endswith((".local", ".internal", ".localhost")):
        raise SourceError("That address is not a public website.")
    addresses: list[str] = []
    try:
        addresses = [str(ipaddress.ip_address(host))]
    except ValueError:
        try:
            addresses = [str(i[4][0]) for i in socket.getaddrinfo(host, None)]
        except OSError:
            addresses = []  # behind a proxy local DNS may not resolve; the request itself will then fail safely
    if any(not ipaddress.ip_address(a.split("%")[0]).is_global for a in addresses):
        raise SourceError("That address is not a public website.")
    return url


def safe_get(url: str) -> bytes:
    """GET with size, time and redirect limits; every redirect target is checked again."""
    for _ in range(4):
        url = assert_public(url)
        try:
            with requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, stream=True, allow_redirects=False) as resp:
                if resp.is_redirect:
                    url = urljoin(url, resp.headers["Location"])
                    continue
                if resp.status_code != 200:
                    raise SourceError(f"the site answered with status {resp.status_code}")
                chunks, size = [], 0
                for chunk in resp.iter_content(65536):
                    size += len(chunk)
                    if size > MAX_BYTES:
                        raise SourceError("the feed is too large")
                    chunks.append(chunk)
                return b"".join(chunks)
        except requests.RequestException as exc:
            raise SourceError("the site could not be reached") from exc
    raise SourceError("the address redirected too many times")


def robots_allows(url: str) -> bool:
    parts = urlsplit(url)
    parser = urllib.robotparser.RobotFileParser()
    try:
        parser.parse(safe_get(f"{parts.scheme}://{parts.netloc}/robots.txt").decode("utf-8", "replace").splitlines())
    except SourceError as exc:
        return "status 404" in str(exc)  # no robots.txt means no restriction; any other failure means do not fetch
    return parser.can_fetch(USER_AGENT, url)


class RSSSource:
    def __init__(self, name: str, url: str):
        self.name, self.url = name, url

    def fetch(self) -> list[RawSignal]:
        if not robots_allows(self.url):
            raise SourceError("robots.txt does not allow this feed, or could not be read")
        time.sleep(1)
        return self.parse(safe_get(self.url))

    def parse(self, payload: bytes) -> list[RawSignal]:
        feed = feedparser.parse(payload)
        if not feed.entries:
            raise SourceError("no feed items were found")
        items = []
        for entry in feed.entries:
            title, link = clean_text(entry.get("title", ""), 300), entry.get("link", "")
            if not title or not link.startswith(("http://", "https://")):
                continue
            stamp = entry.get("published_parsed") or entry.get("updated_parsed")
            published = datetime(*stamp[:6], tzinfo=UTC).date() if stamp else None
            items.append(RawSignal(title, link, self.name, clean_text(entry.get("summary", "")), published))
        return items


def ingest(repo: Repository, adapters: list[SourceAdapter], min_relevance: int = MIN_RELEVANCE) -> IngestReport:
    """Fetch each source, keep items that look relevant to consumer investing, and store new ones."""
    report = IngestReport()
    for adapter in adapters:
        try:
            items = adapter.fetch()
        except SourceError as exc:
            report.errors.append(f"{adapter.name}: {exc}.")
            continue
        for item in items:
            category, relevance = classify(item.title, item.excerpt)
            if relevance < min_relevance:
                report.filtered += 1
                continue
            published = item.published if item.published and item.published <= date.today() else None
            try:
                repo.add_signal(
                    SignalIn(
                        title=item.title,
                        publisher=item.publisher,
                        url=item.url,
                        published_date=published,
                        category=category,
                        summary=item.excerpt or None,
                        relevance=relevance,
                    ),
                    origin="rss",
                    access_level="rss_entry",
                )
                report.added += 1
            except DuplicateError:
                report.duplicates += 1
            except ValueError:
                report.filtered += 1
    if report.added:
        repo.log("Signal", f"Added {report.added} signals from public feeds", "signal")
    return report
