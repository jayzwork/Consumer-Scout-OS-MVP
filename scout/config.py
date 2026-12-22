"""Application configuration and shared vocabularies."""

from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv is a convenience, not a requirement
    pass

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
LIVE_SIGNALS_PATH = DATA_DIR / "live_signals.json"

APP_NAME = "Consumer Scout OS"
TAGLINE = "Discover signals. Identify opportunities. Build conviction."
DESCRIPTION = "An AI-native consumer investment intelligence platform."

CATEGORIES = [
    "Food and beverage",
    "Beauty and personal care",
    "Fashion and lifestyle",
    "Health and wellness",
    "Consumer technology",
    "Commerce and quick commerce",
    "Consumer internet",
    "Consumer fintech",
    "New-age retail",
]

TREND_CATEGORIES = [
    "Food and beverage",
    "Beauty and personal care",
    "Fashion",
    "Wellness",
    "Consumer technology",
    "Digital commerce",
    "Quick commerce",
    "Premiumisation",
    "Value consumption",
    "Convenience",
    "New retail formats",
]

MOMENTUM = ["Emerging", "Accelerating", "Established", "Declining"]

FUNDING_STAGES = [
    "Unavailable",
    "Bootstrapped",
    "Pre-seed",
    "Seed",
    "Pre-Series A",
    "Series A",
    "Series B",
    "Series C",
    "Series D+",
    "Pre-IPO",
    "Listed",
    "Acquired",
]

STAGE_FIT = ["Early-stage fit", "Growth stage", "Comparable only"]

PIPELINE_STAGES = [
    "Discovered",
    "Initial Research",
    "Priority Watchlist",
    "Founder Outreach",
    "Meeting Scheduled",
    "Diligence",
    "Investment Committee",
    "Passed",
    "Archived",
]
# Stages that count as "under evaluation" on the overview.
ACTIVE_STAGES = PIPELINE_STAGES[1:7]

PRIORITIES = ["High", "Medium", "Low"]
RESEARCH_STATUS = ["Not started", "In progress", "Complete", "Blocked"]
INTERACTION_KINDS = ["Email", "Call", "Meeting", "Introduction", "Event", "Other"]

EVIDENCE_TYPES: dict[str, str] = {
    "verified_fact": "Verified fact",
    "source_supported": "Source-supported observation",
    "interpretation": "Analytical interpretation",
    "assumption": "User-entered assumption",
    "unknown": "Unknown / requires validation",
}
EVIDENCE_DEFINITIONS: dict[str, str] = {
    "verified_fact": "Traceable to a statutory filing, exchange filing or official statistic, as reported by "
    "the linked source. The underlying filing itself was not re-audited.",
    "source_supported": "Stated by a named source: press reporting, a company claim or a survey. Not independently confirmed.",
    "interpretation": "Reasoning or arithmetic applied to the evidence. Open to challenge.",
    "assumption": "A number or belief entered by a user, or illustrative inputs. Not evidence.",
    "unknown": "Not available from the sources reviewed. Needs diligence.",
}
SOURCED_TYPES = ("verified_fact", "source_supported")

ACCESS_LEVELS: dict[str, str] = {
    "full_article": "Article text read",
    "rss_entry": "Read through the publisher's public RSS feed",
    "search_summary": "Seen only as a search-engine summary; open the original before relying on it",
    "directory": "Company directory page read",
    "user_entered": "Added by a user",
}

CONCLUSIONS = [
    "High Priority for Further Evaluation",
    "Interesting, Requires Validation",
    "Monitor",
    "Pass",
]

OPPORTUNITY_THRESHOLD = 60.0  # score at which a company counts as an identified opportunity
RECENT_DAYS = 30

SEED_LABEL = "Initial research dataset"
SEED_DISCLAIMER = (
    "Initial research dataset compiled from public sources on 22 December 2026. Interpretations, scores and "
    "theses were drafted with AI assistance from those sources. This is not proprietary research or investment advice."
)

DEFAULT_MODEL = "claude-opus-5-6"


def _secret(name: str) -> str | None:
    """Read a setting from the environment, then from Streamlit secrets if present."""
    value = os.environ.get(name)
    if value:
        return value.strip()
    try:
        import streamlit as st

        if name in st.secrets:
            return str(st.secrets[name]).strip() or None
    except Exception:  # no secrets file, or not running inside Streamlit
        return None
    return None


def db_path() -> Path:
    return Path(_secret("SCOUT_DB_PATH") or DATA_DIR / "scout.db")


def api_key() -> str | None:
    return _secret("ANTHROPIC_API_KEY")


def model_name() -> str:
    return _secret("SCOUT_MODEL") or DEFAULT_MODEL


def public_demo() -> bool:
    """Public deployments give each visitor a private, temporary copy of the database."""
    return (_secret("SCOUT_PUBLIC_DEMO") or "").lower() in {"1", "true", "yes"}


def ai_passcode() -> str | None:
    return _secret("SCOUT_AI_PASSCODE")


def ai_session_limit() -> int:
    try:
        return max(0, int(_secret("SCOUT_AI_SESSION_LIMIT") or 25))
    except ValueError:
        return 25
