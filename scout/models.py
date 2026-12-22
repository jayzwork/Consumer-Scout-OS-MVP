"""Pydantic models that validate everything a user can enter."""

from __future__ import annotations

import re
from datetime import date
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, field_validator, model_validator

from . import config


def _blank_to_none(value: object) -> object:
    return None if isinstance(value, str) and not value.strip() else value


Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=6000)]
OptText = Annotated[Text | None, BeforeValidator(_blank_to_none)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


def clean_url(value: str) -> str:
    """Accept only absolute http(s) URLs. A bare domain is upgraded to https."""
    value = value.strip()
    if "://" not in value and re.match(r"^[\w-]+(\.[\w-]+)+(/.*)?$", value):
        value = "https://" + value
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.hostname or "." not in parts.hostname or " " in value:
        raise ValueError("Enter a full web address, for example https://example.com")
    return value


Url = Annotated[str, BeforeValidator(lambda v: clean_url(v) if isinstance(v, str) else v)]
OptUrl = Annotated[Url | None, BeforeValidator(_blank_to_none)]


def _one_of(value: str, allowed: list[str], label: str) -> str:
    if value not in allowed:
        raise ValueError(f"{label} must be one of: {', '.join(allowed)}")
    return value


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CompanyIn(_Model):
    name: Name
    website: OptUrl = None
    description: OptText = None
    category: str
    subcategory: OptText = None
    geography: OptText = None
    founding_year: int | None = None
    business_model: OptText = None
    customer_segment: OptText = None
    product_offering: OptText = None
    distribution_channels: OptText = None
    funding_stage: str = "Unavailable"
    funding_summary: OptText = None
    known_investors: OptText = None
    competitors: OptText = None
    stage_fit: str = "Early-stage fit"
    positioning: OptText = None
    differentiation: OptText = None
    pricing: OptText = None
    advantages: OptText = None
    risks: OptText = None

    @field_validator("category")
    @classmethod
    def _category(cls, v: str) -> str:
        return _one_of(v, config.CATEGORIES, "Category")

    @field_validator("funding_stage")
    @classmethod
    def _stage(cls, v: str) -> str:
        return _one_of(v, config.FUNDING_STAGES, "Funding stage")

    @field_validator("stage_fit")
    @classmethod
    def _fit(cls, v: str) -> str:
        return _one_of(v, config.STAGE_FIT, "Stage fit")

    @field_validator("founding_year")
    @classmethod
    def _year(cls, v: int | None) -> int | None:
        if v is not None and not 1850 <= v <= date.today().year:
            raise ValueError("Founding year must be between 1850 and this year")
        return v


class SourceIn(_Model):
    title: Name
    publisher: Name
    url: Url
    published_date: date | None = None

    @field_validator("published_date")
    @classmethod
    def _not_future(cls, v: date | None) -> date | None:
        if v and v > date.today():
            raise ValueError("Publication date cannot be in the future")
        return v


class SignalIn(SourceIn):
    category: str
    summary: OptText = None
    why_it_matters: OptText = None
    relevance: int | None = Field(default=None, ge=0, le=100)
    trend_id: int | None = None

    @field_validator("category")
    @classmethod
    def _category(cls, v: str) -> str:
        return _one_of(v, config.CATEGORIES, "Category")


class TrendIn(_Model):
    name: Name
    category: str
    momentum: Literal["Emerging", "Accelerating", "Established", "Declining"]
    momentum_rationale: OptText = None
    behaviour_change: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=6000)]
    drivers: list[str] = []
    segment: OptText = None
    market_implications: OptText = None
    business_models: list[str] = []
    investment_implications: OptText = None
    market_size_note: OptText = "Reliable market size not available. Requires further research."

    @field_validator("category")
    @classmethod
    def _category(cls, v: str) -> str:
        return _one_of(v, config.TREND_CATEGORIES, "Trend category")


class EvidenceIn(_Model):
    claim: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=2000)]
    evidence_type: Literal["verified_fact", "source_supported", "interpretation", "assumption", "unknown"]
    direction: Literal["supports", "challenges", "neutral"] = "neutral"
    source: SourceIn | None = None

    @model_validator(mode="after")
    def _needs_source(self) -> EvidenceIn:
        if self.evidence_type in config.SOURCED_TYPES and self.source is None:
            raise ValueError("A verified fact or source-supported observation needs a source link")
        return self


class InteractionIn(_Model):
    kind: str
    occurred_on: date
    summary: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=6000)]
    founder_id: int | None = None

    @field_validator("kind")
    @classmethod
    def _kind(cls, v: str) -> str:
        return _one_of(v, config.INTERACTION_KINDS, "Interaction type")

    @field_validator("occurred_on")
    @classmethod
    def _past(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Log an interaction after it happens; use the meeting date for future meetings")
        return v


class PipelineIn(_Model):
    stage: str
    priority: str = "Medium"
    research_status: str = "Not started"
    next_step: OptText = None
    follow_up_date: date | None = None
    meeting_date: date | None = None
    notes: OptText = None

    @field_validator("stage")
    @classmethod
    def _stage(cls, v: str) -> str:
        return _one_of(v, config.PIPELINE_STAGES, "Stage")

    @field_validator("priority")
    @classmethod
    def _priority(cls, v: str) -> str:
        return _one_of(v, config.PRIORITIES, "Priority")

    @field_validator("research_status")
    @classmethod
    def _status(cls, v: str) -> str:
        return _one_of(v, config.RESEARCH_STATUS, "Research status")


def friendly_errors(exc: Exception) -> str:
    """Turn a pydantic error into a sentence a user can act on."""
    errors = getattr(exc, "errors", None)
    if not callable(errors):
        return str(exc)
    parts = []
    for err in errors():
        field = " ".join(str(p) for p in err["loc"]).replace("_", " ").strip()
        message = err["msg"].removeprefix("Value error, ")
        parts.append(f"{field.capitalize()}: {message}" if field else message)
    return "; ".join(parts)
