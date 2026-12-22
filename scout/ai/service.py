"""Central Claude service: one entry point for every AI function.

Responsibilities: availability checks, structured output, grounding checks, caching of identical requests, cost
tracking, and translating API failures into messages a user can act on. Retries are left to the SDK.
"""

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from .. import config, scoring
from ..db import Database
from . import prompts, schemas

log = logging.getLogger("scout.ai")

# USD per million tokens (input, output). Check https://platform.claude.com/docs/en/about-claude/pricing before relying on it.
MODELS: dict[str, tuple[str, float, float]] = {
    "claude-opus-5-6": ("Claude Opus 5.6", 4.0, 20.0),
    "claude-sonnet-5-6": ("Claude Sonnet 5.6", 2.0, 10.0),
    "claude-haiku-5-5": ("Claude Haiku 5.5", 0.10, 0.50),
}
FALLBACK_BETA = "server-side-fallback-2026-07-01"
NO_SERVER_FALLBACK = {"claude-haiku-5-5"}
MAX_INPUT_CHARS = 120_000
URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.I)


@dataclass(frozen=True)
class Task:
    label: str
    schema: type[BaseModel]
    effort: str
    max_tokens: int
    typical_output: int  # used only for the cost estimate shown before a call


TASKS: dict[str, Task] = {
    "signal_analysis": Task("Consumer signal analysis", schemas.SignalAnalysis, "low", 8_000, 900),
    "trend_identification": Task("Trend identification", schemas.TrendIdentification, "medium", 16_000, 3_000),
    "company_research": Task("Company research brief", schemas.ResearchBrief, "medium", 16_000, 2_500),
    "relevance": Task("Company relevance assessment", schemas.RelevanceAssessment, "low", 8_000, 1_200),
    "business_model": Task("Business model analysis", schemas.BusinessModelAnalysis, "medium", 16_000, 3_000),
    "economics": Task("Consumer economics review", schemas.EconomicsReview, "low", 8_000, 900),
    "thesis": Task("Investment thesis", schemas.Thesis, "high", 48_000, 9_000),
    "challenge": Task("Thesis challenge", schemas.ThesisChallenge, "high", 32_000, 5_000),
    "founder_questions": Task("Founder diligence questions", schemas.FounderQuestions, "medium", 16_000, 2_500),
    "scoring": Task("Opportunity scoring", schemas.OpportunityScore, "medium", 16_000, 2_000),
    "engine": Task("Thesis-to-opportunity engine", schemas.EngineOutput, "high", 48_000, 7_000),
}


class AIError(Exception):
    """A failure with a message that is safe and useful to show the user."""


class AIUnavailable(AIError):
    """No credentials are configured, or AI is switched off for this session."""


@dataclass
class AIResult:
    output: dict[str, Any]
    model: str
    cached: bool
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    adjustments: int = 0  # number of ungrounded references or links removed after the model replied


def is_configured() -> bool:
    return bool(config.api_key())


def estimate_cost(task: str, research_file: str, model: str | None = None) -> float:
    """Rough pre-call estimate at about 3.5 characters per token. Actual usage is recorded after the call."""
    _, price_in, price_out = MODELS.get(model or config.model_name(), MODELS[config.DEFAULT_MODEL])
    tokens_in = (len(research_file) + len(prompts.SYSTEM) + 6000) / 3.5
    return (tokens_in * price_in + TASKS[task].typical_output * price_out) / 1_000_000


# -- grounding ----------------------------------------------------------------------------------
def _walk(node: Any) -> Iterator[dict[str, Any]]:
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _strip_urls(node: Any) -> tuple[Any, int]:
    if isinstance(node, str):
        clean, count = URL_RE.subn("[link removed: not from the evidence ledger]", node)
        return clean, count
    if isinstance(node, list):
        pairs = [_strip_urls(v) for v in node]
        return [p[0] for p in pairs], sum(p[1] for p in pairs)
    if isinstance(node, dict):
        pairs = {k: _strip_urls(v) for k, v in node.items()}
        return {k: p[0] for k, p in pairs.items()}, sum(p[1] for p in pairs.values())
    return node, 0


def ground(output: dict[str, Any], refs: dict[str, str], company_ids: set[int] | None = None) -> tuple[dict[str, Any], int]:
    """Enforce the evidence rules in code instead of trusting the model.

    - references that are not in the ledger are dropped;
    - a claim may not carry a stronger evidence type than the items it cites;
    - web addresses written by the model are removed, because it was given none;
    - companies that were not supplied are removed.
    """
    output, changes = _strip_urls(output)
    for node in _walk(output):
        if "refs" in node and isinstance(node["refs"], list):
            valid = [r for r in dict.fromkeys(node["refs"]) if r in refs]
            changes += len(node["refs"]) - len(valid)
            node["refs"] = valid
            if node.get("type") in config.SOURCED_TYPES:
                kinds = {refs[r] for r in valid}
                allowed = (
                    "verified_fact" if "verified_fact" in kinds else "source_supported" if "source_supported" in kinds else "interpretation"
                )
                if node["type"] == "verified_fact" and allowed != "verified_fact" or allowed == "interpretation":
                    node["type"] = allowed
                    changes += 1
        if company_ids is not None:
            for key, value in list(node.items()):
                if isinstance(value, list) and value and all(isinstance(v, dict) and "company_id" in v for v in value):
                    kept = [v for v in value if v["company_id"] in company_ids]
                    changes += len(value) - len(kept)
                    node[key] = kept
    return output, changes


def _check_complete(task: str, out: dict[str, Any]) -> None:
    """Business rules that a JSON schema cannot express."""

    def exact(items: list[dict[str, Any]], expected: list[str], label: str) -> None:
        keys = [i["key"] for i in items]
        if sorted(keys) != sorted(expected):
            raise AIError(f"Claude returned an incomplete {label}. Nothing was saved. Try again.")

    if task == "thesis":
        exact(out["sections"], list(schemas.THESIS_SECTIONS), "thesis")
    elif task == "business_model":
        exact(out["fields"], list(schemas.BUSINESS_FIELDS), "business model analysis")
    elif task == "scoring":
        exact(out["dimensions"], list(scoring.DIMENSIONS), "score")
        for d in out["dimensions"]:
            d["score"] = min(10.0, max(0.0, float(d["score"])))
    elif task == "signal_analysis":
        out["relevance"] = min(100, max(0, int(out["relevance"])))


class AIService:
    def __init__(self, db: Database, client: Any | None = None, model: str | None = None):
        self.db = db
        self.model = model or config.model_name()
        self._client = client

    def _get_client(self) -> Any:
        if self._client is None:
            key = config.api_key()
            if not key:
                raise AIUnavailable(
                    "Claude is not configured. Add ANTHROPIC_API_KEY to your .env file or Streamlit "
                    "secrets to run new analyses. Saved analyses and all other features still work."
                )
            try:
                import anthropic
            except ImportError as exc:
                raise AIUnavailable("The anthropic package is not installed. Run: pip install -r requirements.txt") from exc
            self._client = anthropic.Anthropic(api_key=key, timeout=600.0, max_retries=2)
        return self._client

    def run(
        self,
        task: str,
        research_file: str,
        refs: dict[str, str] | None = None,
        company_ids: set[int] | None = None,
        extra: str = "",
        use_cache: bool = True,
    ) -> AIResult:
        """Run one AI function. `refs` maps every citable ledger code to its evidence type."""
        if task not in TASKS:
            raise ValueError(f"Unknown AI task: {task}")
        if not research_file.strip():
            raise AIError("There is nothing to analyse yet.")
        if len(research_file) + len(extra) > MAX_INPUT_CHARS:
            raise AIError("This request is larger than the app allows. Select fewer records and try again.")
        spec = TASKS[task]
        user_message = prompts.build_user_message(task, research_file, extra)
        digest = hashlib.sha256("\x1f".join([self.model, task, prompts.SYSTEM, user_message]).encode()).hexdigest()

        if use_cache:
            hit = self.db.one("SELECT * FROM ai_runs WHERE input_hash = ? AND status = 'ok' ORDER BY id DESC LIMIT 1", [digest])
            if hit and hit["output"]:
                return AIResult(hit["output"], hit["model"], cached=True)

        message = self._call(spec, user_message, task, digest)
        usage = message.usage
        tokens_in = (
            (usage.input_tokens or 0)
            + (getattr(usage, "cache_read_input_tokens", 0) or 0)
            + (getattr(usage, "cache_creation_input_tokens", 0) or 0)
        )
        tokens_out = usage.output_tokens or 0
        _, price_in, price_out = MODELS.get(self.model, MODELS[config.DEFAULT_MODEL])
        cost = (tokens_in * price_in + tokens_out * price_out) / 1_000_000

        def record(status: str, output: dict[str, Any] | None = None) -> None:
            self.db.insert(
                "ai_runs",
                {
                    "task": task,
                    "model": self.model,
                    "input_hash": digest,
                    "output": output,
                    "input_tokens": tokens_in,
                    "output_tokens": tokens_out,
                    "cost_usd": cost,
                    "status": status,
                },
            )

        problem = {
            "refusal": "Claude declined this request. Reword it and try again.",
            "max_tokens": "The answer was cut off before it finished. Nothing was saved. Try again.",
            "schema_enforcement_failed": "Claude could not fit its answer to the required structure. Try again.",
        }.get(message.stop_reason or "")
        if problem or message.stop_reason != "end_turn":
            record(message.stop_reason or "unknown_stop")
            raise AIError(problem or "Claude stopped before finishing. Nothing was saved. Try again.")

        text = "".join(b.text for b in message.content if b.type == "text")
        try:
            output = spec.schema.model_validate_json(text).model_dump()
            output, changes = ground(output, refs or {}, company_ids)
            _check_complete(task, output)
        except (ValidationError, AIError) as exc:
            record("invalid_output")
            if isinstance(exc, AIError):
                raise
            raise AIError("Claude's answer did not pass validation. Nothing was saved. Try again.") from exc
        record("ok", output)
        return AIResult(output, message.model, False, tokens_in, tokens_out, cost, changes)

    def _call(self, spec: Task, user_message: str, task: str, digest: str) -> Any:
        client = self._get_client()
        import anthropic

        schema = anthropic.transform_schema(spec.schema)
        request: dict[str, Any] = {
            "model": self.model,
            "max_tokens": spec.max_tokens,
            "system": prompts.SYSTEM,
            "thinking": {"type": "adaptive"},
            "output_config": {"effort": spec.effort, "format": {"type": "json_schema", "schema": schema}},
            "messages": [{"role": "user", "content": user_message}],
        }
        if self.model not in NO_SERVER_FALLBACK:
            request |= {"betas": [FALLBACK_BETA], "fallbacks": "default"}
        try:
            with client.beta.messages.stream(**request) as stream:
                return stream.get_final_message()
        except anthropic.AuthenticationError as exc:
            error, text = exc, "The Anthropic API key was rejected. Check ANTHROPIC_API_KEY."
        except anthropic.PermissionDeniedError as exc:
            error, text = exc, f"This API key does not have access to {self.model}. Choose another model in Settings."
        except anthropic.NotFoundError as exc:
            error, text = exc, f"The model {self.model} is not available to this key. Choose another model in Settings."
        except anthropic.RateLimitError as exc:
            error, text = exc, "Claude is rate limited right now. Wait a minute and try again."
        except anthropic.BadRequestError as exc:
            error, text = exc, (f"Claude rejected the request. Check that the account has credit and that its settings allow {self.model}.")
        except anthropic.InternalServerError as exc:
            error, text = exc, "The Claude API is temporarily unavailable. Try again shortly."
        except anthropic.APIStatusError as exc:
            error, text = exc, f"The Claude API returned an error (status {exc.status_code}). Try again."
        except anthropic.APIConnectionError as exc:
            error, text = exc, "Could not reach the Claude API. Check the network connection and try again."
        # Log the failure class only: never the key, the prompt or the response body.
        log.warning("AI task %s failed: %s", task, type(error).__name__)
        self.db.insert("ai_runs", {"task": task, "model": self.model, "input_hash": digest, "status": type(error).__name__})
        raise AIError(text) from error

    def usage_summary(self) -> dict[str, Any]:
        return (
            self.db.one("""SELECT COUNT(*) AS calls, COALESCE(SUM(input_tokens),0) AS input_tokens,
                              COALESCE(SUM(output_tokens),0) AS output_tokens, COALESCE(SUM(cost_usd),0) AS cost_usd,
                              COALESCE(SUM(status != 'ok'),0) AS failed FROM ai_runs""")
            or {}
        )
