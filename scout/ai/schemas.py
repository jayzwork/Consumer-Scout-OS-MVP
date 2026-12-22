"""Structured output contracts for every AI function."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EvidenceKind = Literal["verified_fact", "source_supported", "interpretation", "assumption", "unknown"]
Conclusion = Literal["High Priority for Further Evaluation", "Interesting, Requires Validation", "Monitor", "Pass"]
Severity = Literal["High", "Medium", "Low"]

# Order and titles follow the institutional memo format. Keys are used in storage and exports.
THESIS_SECTIONS: dict[str, str] = {
    "executive_summary": "Executive Summary",
    "company_overview": "Company Overview",
    "consumer_problem": "Consumer Problem",
    "value_proposition": "Product and Value Proposition",
    "why_now": "Why Now?",
    "market_opportunity": "Market Opportunity",
    "business_model": "Business Model",
    "consumer_economics": "Consumer Economics",
    "growth_potential": "Growth Potential",
    "competitive_landscape": "Competitive Landscape",
    "competitive_advantage": "Competitive Advantage",
    "founder_assessment": "Founder Assessment",
    "key_risks": "Key Investment Risks",
    "bear_case": "Bear Case",
    "diligence_questions": "Diligence Questions",
    "recommendation": "Investment Recommendation",
}

BUSINESS_FIELDS: dict[str, str] = {
    "revenue_streams": "Revenue streams",
    "pricing_strategy": "Pricing strategy",
    "acquisition_channels": "Customer acquisition channels",
    "repeat_potential": "Repeat purchase potential",
    "distribution_economics": "Distribution economics",
    "gross_margin_drivers": "Gross margin drivers",
    "contribution_margin": "Contribution margin considerations",
    "inventory": "Inventory requirements",
    "working_capital": "Working capital requirements",
    "operational_complexity": "Operational complexity",
    "technology": "Technology differentiation",
}

CHALLENGE_AREAS = [
    "Weak assumption",
    "Missing evidence",
    "Overestimated market",
    "Customer acquisition",
    "Retention",
    "Margin pressure",
    "Competitive threat",
    "Operational complexity",
    "Regulation",
    "Reason it may fail",
]


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Claim(_Out):
    text: str = Field(description="One specific statement, in plain language.")
    type: EvidenceKind
    refs: list[str] = Field(description="Evidence reference codes from the supplied ledger. Empty if none apply.")


class SignalAnalysis(_Out):
    behaviour_change: str
    target_customer: str
    problem_solved: str
    why_it_matters: str = Field(description="Two sentences at most, written for an early-stage consumer investor.")
    category: str
    relevance: int = Field(description="0 to 100: relevance to early-stage consumer investing")
    related_trend_id: int | None = Field(description="Id of the best matching supplied trend, or null")
    counter_view: str
    open_questions: list[str]


class TrendDraft(_Out):
    name: str
    category: str
    momentum: Literal["Emerging", "Accelerating", "Established", "Declining"]
    momentum_rationale: str
    behaviour_change: str
    drivers: list[str]
    segment: str
    market_implications: str
    business_models: list[str]
    investment_implications: str
    supporting_signal_ids: list[int]
    challenging_view: str


class TrendIdentification(_Out):
    trends: list[TrendDraft] = Field(description="At most three trends, strongest first")
    caveat: str


class ResearchBrief(_Out):
    summary: str
    what_is_established: list[Claim]
    what_is_claimed_only: list[Claim]
    gaps: list[str]
    contradictions: list[str]
    next_research_steps: list[str]


class CompanyRelevance(_Out):
    company_id: int
    fit: Literal["Direct", "Adjacent", "Weak"]
    reason: str
    refs: list[str]


class RelevanceAssessment(_Out):
    assessments: list[CompanyRelevance]


class BusinessField(_Out):
    key: Literal[
        "revenue_streams",
        "pricing_strategy",
        "acquisition_channels",
        "repeat_potential",
        "distribution_economics",
        "gross_margin_drivers",
        "contribution_margin",
        "inventory",
        "working_capital",
        "operational_complexity",
        "technology",
    ]
    text: str
    type: EvidenceKind
    refs: list[str]


class BusinessModelAnalysis(_Out):
    fields: list[BusinessField] = Field(description="Exactly one entry for each of the eleven keys")


class EconomicsReview(_Out):
    headline: str
    observations: list[str]
    most_sensitive_assumption: str
    break_even_condition: str
    assumptions_to_validate: list[str]


class ThesisSection(_Out):
    key: Literal[
        "executive_summary",
        "company_overview",
        "consumer_problem",
        "value_proposition",
        "why_now",
        "market_opportunity",
        "business_model",
        "consumer_economics",
        "growth_potential",
        "competitive_landscape",
        "competitive_advantage",
        "founder_assessment",
        "key_risks",
        "bear_case",
        "diligence_questions",
        "recommendation",
    ]
    narrative: str = Field(description="Two to five sentences. No headings.")
    claims: list[Claim]


class Thesis(_Out):
    sections: list[ThesisSection] = Field(description="Exactly one entry for each of the sixteen keys, in order")
    conclusion: Conclusion
    conclusion_rationale: str


class Challenge(_Out):
    area: Literal[
        "Weak assumption",
        "Missing evidence",
        "Overestimated market",
        "Customer acquisition",
        "Retention",
        "Margin pressure",
        "Competitive threat",
        "Operational complexity",
        "Regulation",
        "Reason it may fail",
    ]
    severity: Severity
    challenge: str
    type: EvidenceKind
    refs: list[str]
    resolving_test: str = Field(description="The specific data or test that would settle this point")


class ThesisChallenge(_Out):
    verdict: str = Field(description="The sceptic's view in three sentences or fewer")
    challenges: list[Challenge]
    kill_criteria: list[str]
    suggested_conclusion: Conclusion


class FounderQuestions(_Out):
    checklist: list[str] = Field(description="What to verify about the founders before the first meeting")
    questions: list[FounderQuestion]


class FounderQuestion(_Out):
    theme: str
    question: str
    why_ask: str
    strong_answer: str


class DimensionScore(_Out):
    key: Literal[
        "consumer_relevance",
        "market_opportunity",
        "scalability",
        "differentiation",
        "growth_signals",
        "technology_leverage",
        "evidence_quality",
    ]
    score: float = Field(description="0 to 10, in steps of 0.5")
    reasoning: str
    refs: list[str]


class OpportunityScore(_Out):
    dimensions: list[DimensionScore] = Field(description="Exactly one entry for each of the seven keys")
    missing_information: list[str]


class ModelOption(_Out):
    model: str
    logic: str
    main_weakness: str


class EngineConsumer(_Out):
    changing_behaviour: str
    target_customer: str
    problem: str
    frequency: str
    adoption_drivers: list[str]


class EngineMarket(_Out):
    structure: str
    segments: list[str]
    alternatives: list[str]
    pricing_dynamics: str
    distribution: str
    purchase_frequency: str
    potential_margins: str
    adoption_barriers: list[str]


class EngineThesis(_Out):
    core_thesis: str
    why_now: str
    consumer_insight: str
    market_opportunity: str
    business_model: str
    competitive_advantage: str
    scalability: str
    key_risks: list[str]
    counterarguments: list[str]
    invalidation: list[str]


class ValidationStep(_Out):
    question: str
    evidence_needed: str
    how_to_get_it: str
    threshold: str


class EngineOutput(_Out):
    title: str
    consumer: EngineConsumer
    market: EngineMarket
    business_models: list[ModelOption]
    companies: list[CompanyRelevance]
    thesis: EngineThesis
    evidence_used: list[Claim]
    founder_checklist: list[str]
    founder_questions: list[str]
    validation_plan: list[ValidationStep]


FounderQuestions.model_rebuild()
