"""Shared building blocks. Every piece of stored text is escaped before it reaches HTML."""

from __future__ import annotations

import html
import logging
import tempfile
import uuid
from collections.abc import Callable, Iterable
from datetime import date
from pathlib import Path
from typing import Any

import streamlit as st
from pydantic import ValidationError

from .. import config
from ..ai.service import MODELS, AIError, AIResult, AIService, is_configured
from ..db import Database
from ..models import friendly_errors
from ..repository import Repository
from ..seed import ensure_ready
from ..workflows import Request
from .theme import TONE

log = logging.getLogger("scout.ui")
esc = html.escape

ORIGIN = {
    "seed": "Seed research",
    "ai": "Generated with Claude",
    "user": "Entered by you",
    "template": "Working draft, no AI used",
    "rss": "Public feed",
}


# -- state --------------------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading the research database")
def _shared_db(path: str) -> Database:
    db = Database(path)
    ensure_ready(db)
    return db


def repo() -> Repository:
    """The shared local database, or a private temporary copy per visitor on a public deployment."""
    if not config.public_demo():
        return Repository(_shared_db(str(config.db_path())))
    if "session_db" not in st.session_state:
        folder = Path(tempfile.gettempdir()) / "consumer-scout"
        folder.mkdir(exist_ok=True)
        _drop_old_copies(folder)
        db = Database(folder / f"{uuid.uuid4().hex}.db")
        with st.spinner("Preparing your private copy of the dataset"):
            ensure_ready(db)
        st.session_state["session_db"] = db
    return Repository(st.session_state["session_db"])


def _drop_old_copies(folder: Path, max_age_hours: int = 24) -> None:
    import time

    for path in folder.glob("*.db"):
        try:
            if time.time() - path.stat().st_mtime > max_age_hours * 3600:
                path.unlink()
        except OSError:
            continue


PAGES: dict[str, Any] = {}


def go(page: str, **state: Any) -> None:
    """Open a page, carrying record ids in session state."""
    st.session_state.update(state)
    st.switch_page(PAGES[page])


def link(label: str, page: str, key: str, **state: Any) -> None:
    """A text link to a record in the app."""
    if st.button(plain(label), key=key, type="tertiary"):
        go(page, **state)


def flash(message: str, icon: str | None = None) -> None:
    """Show a confirmation after the next rerun."""
    st.session_state.setdefault("_flash", []).append((message, icon))


def show_flashes() -> None:
    for message, icon in st.session_state.pop("_flash", []):
        st.toast(message, icon=icon)


def guarded(action: Callable[[], Any], success: str | None = None, rerun: bool = True) -> Any:
    """Run a write, turning validation problems into readable messages and unexpected errors into a safe one."""
    try:
        result = action()
    except ValidationError as exc:
        st.error(friendly_errors(exc))
        return None
    except ValueError as exc:  # includes DuplicateError
        st.error(str(exc))
        return None
    except Exception:
        log.exception("Unexpected error while saving")
        st.error("Something went wrong and nothing was saved. The details are in the application log.")
        return None
    if success:
        flash(success)
    if rerun:
        st.rerun()
    return result


# -- text ---------------------------------------------------------------------------------------
def plain(text: str) -> str:
    """Neutralise Markdown in stored text used inside a widget label."""
    for char in "\\`*_[]#$~<>|:":
        text = text.replace(char, "\\" + char)
    return text


def h(markup: str) -> None:
    """Render markup without Markdown parsing, so stored text cannot change the formatting."""
    st.html(markup)


def ext(url: str | None, label: str) -> str:
    """External link, only for http(s) addresses."""
    if not url or not url.startswith(("https://", "http://")):
        return esc(label)
    return f'<a href="{esc(url, quote=True)}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>'


def count(number: int, noun: str) -> str:
    """'1 signal', '2 signals', '3 companies'."""
    if number == 1:
        return f"1 {noun}"
    return f"{number} {noun[:-1]}ies" if noun.endswith("y") else f"{number} {noun}s"


def day(value: str | None, missing: str = "date unavailable") -> str:
    if not value:
        return missing
    try:
        d = date.fromisoformat(value[:10])
    except ValueError:
        return missing
    return f"{d.day} {d:%b %Y}"


def header(title: str, subtitle: str) -> None:
    show_flashes()
    st.title(title)
    h(f'<p class="cs-sub">{esc(subtitle)}</p>')


def tag(text: str, tone: str | None = None) -> str:
    return f'<span class="cs-tag {TONE.get(text, "") if tone is None else tone}">{esc(text)}</span>'


def evidence_tag(kind: str) -> str:
    return f'<span class="cs-tag {TONE[kind]}" title="{esc(config.EVIDENCE_DEFINITIONS[kind])}">{esc(config.EVIDENCE_TYPES[kind])}</span>'


def tags(*items: str | None) -> None:
    h("".join(tag(i) for i in items if i))


def label(text: str) -> None:
    h(f'<div class="cs-label">{esc(text)}</div>')


def body(text: str | None, missing: str = "Unavailable") -> None:
    h(f'<div class="cs-body">{esc(text or missing)}</div>')


def note(text: str) -> None:
    h(f'<div class="cs-note">{esc(text)}</div>')


def bullets(items: Iterable[str] | None, missing: str = "Nothing recorded.") -> None:
    rows = [f"<li>{esc(str(i))}</li>" for i in items or []]
    h(f'<ul class="cs-list">{"".join(rows)}</ul>' if rows else f'<div class="cs-meta">{esc(missing)}</div>')


def facts(pairs: Iterable[tuple[str, str | None]], raw: bool = False) -> None:
    """Label and value rows. With raw=True the values are already safe HTML."""
    out = "".join(
        f"<dt>{esc(k)}</dt><dd>{(v if raw else esc(str(v))) if v else '<span class=cs-meta>Unavailable</span>'}</dd>" for k, v in pairs
    )
    h(f'<dl class="cs-dl">{out}</dl>')


def table(headers: list[str], rows: list[list[str]], numeric: set[int] | None = None) -> None:
    """A compact table. Cells must already be safe HTML."""
    numeric = numeric or set()
    cls = lambda i: ' class="n"' if i in numeric else ""  # noqa: E731
    head = "".join(f"<th{cls(i)}>{esc(x)}</th>" for i, x in enumerate(headers))
    out = "".join("<tr>" + "".join(f"<td{cls(i)}>{c}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows)
    h(f'<div class="cs-scroll"><table class="cs-table"><thead><tr>{head}</tr></thead><tbody>{out}</tbody></table></div>')


def empty(message: str) -> None:
    h(f'<div class="cs-note">{esc(message)}</div>')


# -- evidence -----------------------------------------------------------------------------------
def ref_index(items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {e["ref"]: e for e in items}


def refs_html(refs: list[str] | None, index: dict[str, dict[str, Any]]) -> str:
    """Reference codes: hover for the claim, click for the source."""
    out = []
    for r in refs or []:
        e = index.get(r)
        if not e:
            out.append(f'<span class="cs-ref plain" title="This evidence item is no longer in the ledger">{esc(r)}</span>')
            continue
        title = esc(e["claim"] + (f" ({e['publisher']}, {day(e['published_date'])})" if e["publisher"] else ""), quote=True)
        if e["source_url"] and e["source_url"].startswith(("https://", "http://")):
            out.append(
                f'<a class="cs-ref" href="{esc(e["source_url"], quote=True)}" target="_blank" '
                f'rel="noopener noreferrer" title="{title}">{esc(r)}</a>'
            )
        else:
            out.append(f'<span class="cs-ref plain" title="{title}">{esc(r)}</span>')
    return "".join(out)


def claims(items: list[dict[str, Any]], index: dict[str, dict[str, Any]]) -> None:
    rows = "".join(f"<li>{evidence_tag(c['type'])}{esc(c['text'])}{refs_html(c.get('refs'), index)}</li>" for c in items)
    if rows:
        h(f'<ul class="cs-claims">{rows}</ul>')


def ledger(items: list[dict[str, Any]], missing: str = "No evidence recorded.") -> None:
    if not items:
        empty(missing)
        return
    rows = []
    for e in items:
        src = ""
        if e["source_url"]:
            src = (
                f'<div class="cs-meta">{ext(e["source_url"], e["source_title"])}<br>{esc(e["publisher"])}, '
                f"{day(e['published_date'])}. {esc(config.ACCESS_LEVELS.get(e['access_level'], ''))}.</div>"
            )
        rows.append(f"<li>{evidence_tag(e['evidence_type'])}<span class='cs-meta'>{esc(e['ref'])}</span><br>{esc(e['claim'])}{src}</li>")
    h(f'<ul class="cs-claims">{"".join(rows)}</ul>')


def score_table(dims: dict[str, dict[str, Any]], index: dict[str, dict[str, Any]]) -> None:
    from ..scoring import DIMENSIONS, contributions

    points = contributions({k: v["score"] for k, v in dims.items()})
    rows = []
    for key, (name, weight, _) in DIMENSIONS.items():
        d = dims[key]
        rows.append(
            [
                esc(name),
                f"{d['score']:g}<div class='cs-bar'><i style='width:{d['score'] * 10:.0f}%'></i></div>",
                f"{points[key]:g} of {weight}",
                esc(d.get("reasoning") or "No reasoning recorded.") + refs_html(d.get("evidence_refs"), index),
            ]
        )
    table(["Dimension", "Score /10", "Points", "Reasoning and evidence"], rows, {2})


def provenance(origin: str, created: str | None = None) -> None:
    text = ORIGIN.get(origin, origin) + (f", {day(created)}" if created else "")
    if origin == "seed":
        text += ". Drafted with AI assistance from the cited public sources; not proprietary research."
    h(f'<div class="cs-meta">{esc(text)}</div>')


# -- AI -----------------------------------------------------------------------------------------
def demo_mode() -> bool:
    return bool(st.session_state.get("demo_mode", False))


def ai_blocker() -> str | None:
    """Why live AI cannot run right now, or None."""
    if demo_mode():
        return "Demo Mode is on, so live Claude calls are off. Turn it off in the sidebar."
    if not is_configured():
        return "Claude is not configured. Add an API key (see Settings) to run this analysis."
    if config.ai_passcode() and not st.session_state.get("ai_unlocked"):
        return "Live AI on this deployment needs a passcode. Enter it in Settings."
    if st.session_state.get("ai_calls", 0) >= config.ai_session_limit():
        return "This session has reached its limit for live Claude calls."
    return None


def model() -> str:
    return st.session_state.get("model") or config.model_name()


def service(r: Repository) -> AIService:
    return AIService(r.db, model=model())


def ai_button(
    caption: str,
    key: str,
    build: Callable[[], Request],
    r: Repository,
    *,
    primary: bool = False,
    fresh: bool = False,
    show_reason: bool = True,
) -> AIResult | None:
    """A button that runs one AI function. When AI is unavailable it is replaced by the reason, never a dead button."""
    reason = ai_blocker()
    if reason:
        if show_reason:
            h(f'<div class="cs-meta">{esc(caption)}: {esc(reason)}</div>')
        return None
    request = build()
    clicked = st.button(
        caption,
        key=key,
        type="primary" if primary else "secondary",
        help=f"One call to {MODELS.get(model(), (model(),))[0]}, about ${request.cost():.2f}. "
        "An identical earlier request is reused at no cost.",
    )
    if not clicked:
        return None
    try:
        with st.spinner("Claude is working on this. Longer analyses can take a few minutes."):
            result = request.run(service(r), use_cache=not fresh)
    except AIError as exc:
        st.error(str(exc))
        return None
    except Exception:
        log.exception("Unexpected error in AI task %s", request.task)
        st.error("The analysis failed unexpectedly. Nothing was saved. The details are in the application log.")
        return None
    if not result.cached:
        st.session_state["ai_calls"] = st.session_state.get("ai_calls", 0) + 1
    detail = "Reused an identical earlier analysis at no cost." if result.cached else f"Analysis complete. Cost ${result.cost_usd:.3f}."
    if result.adjustments:
        detail += f" {result.adjustments} unsupported reference(s) or link(s) were removed or downgraded."
    flash(detail)
    return result


# -- selectors ----------------------------------------------------------------------------------
def company_picker(r: Repository, state_key: str = "company_id", label_text: str = "Company") -> dict[str, Any] | None:
    """Company selector that follows links from other pages."""
    rows = r.companies(sort="Name")
    if not rows:
        empty("No companies are tracked yet. Add one in Opportunity Radar, or reload the seed dataset in Settings.")
        return None
    ids = [c["id"] for c in rows]
    names = {c["id"]: c["name"] for c in rows}
    current = st.session_state.get(state_key)
    index = ids.index(current) if current in ids else 0
    chosen = st.selectbox(label_text, ids, index=index, format_func=names.get, key=f"{state_key}_{current}")
    st.session_state[state_key] = chosen
    return r.company(chosen)
