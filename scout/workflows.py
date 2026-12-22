"""Research workflows: what each AI function receives, how its output is stored, and what works without AI."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from . import config
from .ai import context
from .ai.schemas import THESIS_SECTIONS
from .ai.service import AIResult, AIService, estimate_cost
from .models import TrendIn
from .repository import Repository
from .scoring import DIMENSIONS


@dataclass
class Request:
    """Everything one AI call needs. Building it makes no network request."""

    task: str
    research_file: str
    refs: dict[str, str] = field(default_factory=dict)
    company_ids: set[int] | None = None
    extra: str = ""

    def cost(self) -> float:
        return estimate_cost(self.task, self.research_file + self.extra)

    def run(self, service: AIService, use_cache: bool = True) -> AIResult:
        return service.run(self.task, self.research_file, self.refs, self.company_ids, self.extra, use_cache)


# -- requests -----------------------------------------------------------------------------------
def company_request(repo: Repository, task: str, company_id: int, extra: str = "") -> Request:
    """Company tasks: company_research, business_model, thesis, founder_questions, scoring."""
    data, refs = context.company_file(repo, company_id, with_analysis=task in {"thesis", "founder_questions"})
    if task == "scoring":
        data["scoring_guide"] = context.scoring_guide()
    return Request(task, context.dump(data), refs, extra=extra)


def _add_cited(repo: Repository, thesis: dict[str, Any], data: dict[str, Any], refs: dict[str, str]) -> None:
    """A thesis may cite evidence about a trend or a competitor. Send those items too, so the citations stay valid."""
    cited = {r for s in (thesis["content"] or {}).values() for c in s.get("claims") or [] for r in c.get("refs") or []}
    extra = [e for e in repo.evidence() if e["ref"] in cited - set(refs)]
    data["other_cited_evidence"] = context.ledger(extra)
    refs.update({e["ref"]: e["evidence_type"] for e in extra})


def revision_request(repo: Repository, thesis: dict[str, Any], direction: str = "") -> Request:
    """Rewrite an existing thesis, answering its latest challenge."""
    data, refs = context.company_file(repo, thesis["company_id"], with_analysis=True)
    _add_cited(repo, thesis, data, refs)
    data["previous_thesis"] = {"conclusion": thesis["conclusion"], "sections": thesis["content"]}
    data["challenge_to_address"] = (repo.challenge(thesis["id"]) or {}).get("content") or "none"
    return Request("thesis", context.dump(data), refs, extra=direction)


def challenge_request(repo: Repository, thesis: dict[str, Any]) -> Request:
    data, refs = context.company_file(repo, thesis["company_id"])
    _add_cited(repo, thesis, data, refs)
    data["thesis_under_review"] = {
        "conclusion": thesis["conclusion"],
        "rationale": thesis["conclusion_rationale"],
        "sections": thesis["content"],
    }
    return Request("challenge", context.dump(data), refs)


def economics_request(company_name: str, inputs: dict[str, Any], result: dict[str, Any]) -> Request:
    return Request(
        "economics",
        context.dump(
            {
                "company": company_name,
                "note": "Every input is an assumption entered by the user, not company data.",
                "inputs_inr": inputs,
                "calculated_inr": result,
            }
        ),
    )


def signal_request(repo: Repository, signal: dict[str, Any]) -> Request:
    text, _ = context.signal_file(repo, signal)
    return Request("signal_analysis", text)


def trends_request(repo: Repository, signals: list[dict[str, Any]]) -> Request:
    return Request("trend_identification", context.trend_signals_file(repo, signals))


def candidates_request(repo: Repository, task: str, observation: str, companies: list[dict[str, Any]], extra: str = "") -> Request:
    """Tasks that weigh several companies against one observation: engine and relevance."""
    candidates, refs, ids = context.candidates_file(repo, companies)
    return Request(task, context.dump({"observation": observation, "candidate_companies": candidates}), refs, ids, extra)


# -- storage ------------------------------------------------------------------------------------
def thesis_content(output: dict[str, Any]) -> dict[str, Any]:
    return {s["key"]: {"narrative": s["narrative"], "claims": s["claims"]} for s in output["sections"]}


def save_thesis(repo: Repository, company_id: int, output: dict[str, Any]) -> int:
    return repo.save_thesis(company_id, output["conclusion"], output["conclusion_rationale"], thesis_content(output), "ai")


def save_score(repo: Repository, company_id: int, output: dict[str, Any]) -> int:
    dims = {d["key"]: {"score": d["score"], "reasoning": d["reasoning"], "evidence_refs": d["refs"]} for d in output["dimensions"]}
    return repo.save_score(company_id, dims, output["missing_information"], origin="ai")


def save_business_analysis(repo: Repository, company_id: int, output: dict[str, Any]) -> None:
    analysis = {f["key"]: {"type": f["type"], "text": f["text"], "refs": f["refs"]} for f in output["fields"]}
    repo.db.update("companies", company_id, {"business_analysis": analysis})
    name = (repo.db.get("companies", company_id) or {}).get("name")
    repo.log("Research", f"Updated the business model analysis for {name}", "company", company_id)


def save_signal_analysis(repo: Repository, signal_id: int, output: dict[str, Any]) -> None:
    trend_id = output.get("related_trend_id")
    if not repo.db.get("trends", trend_id):
        trend_id = None
    changes: dict[str, Any] = {"why_it_matters": output["why_it_matters"], "relevance": output["relevance"]}
    if trend_id:
        changes["trend_id"] = trend_id
    if output["category"] in config.CATEGORIES:
        changes["category"] = output["category"]
    repo.db.update("signals", signal_id, changes)
    repo.log("Signal", "Analysed a signal with Claude", "signal", signal_id)


def save_trend_draft(repo: Repository, draft: dict[str, Any], allowed_signals: set[int]) -> int:
    values = {
        k: draft[k]
        for k in (
            "name",
            "momentum",
            "momentum_rationale",
            "behaviour_change",
            "drivers",
            "segment",
            "market_implications",
            "business_models",
            "investment_implications",
        )
    }
    category = draft["category"] if draft["category"] in config.TREND_CATEGORIES else "Digital commerce"
    trend_id = repo.save_trend(TrendIn(**values, category=category), origin="ai")
    for signal_id in set(draft["supporting_signal_ids"]) & allowed_signals:
        repo.db.execute("UPDATE signals SET trend_id = ? WHERE id = ? AND trend_id IS NULL", [trend_id, signal_id])
    if draft["challenging_view"].strip():
        repo.db.insert(
            "evidence",
            {
                "ref": f"T-AI{trend_id}",
                "trend_id": trend_id,
                "claim": draft["challenging_view"],
                "evidence_type": "interpretation",
                "direction": "challenges",
                "origin": "ai",
            },
        )
    return trend_id


def brief_as_text(output: dict[str, Any]) -> str:
    """Flatten a research brief into a readable note."""

    def bullets(title: str, items: list[Any]) -> str:
        rows = [f"- {i['text']}" + (f" [{', '.join(i['refs'])}]" if i["refs"] else "") if isinstance(i, dict) else f"- {i}" for i in items]
        return f"{title}\n" + "\n".join(rows) if rows else ""

    blocks = [
        output["summary"],
        bullets("Established", output["what_is_established"]),
        bullets("Claimed only", output["what_is_claimed_only"]),
        bullets("Contradictions", output["contradictions"]),
        bullets("Gaps", output["gaps"]),
        bullets("Next research steps", output["next_research_steps"]),
    ]
    return "\n\n".join(b for b in blocks if b)


def questions_as_text(output: dict[str, Any]) -> str:
    lines = ["Founder checklist"] + [f"- {c}" for c in output["checklist"]] + [""]
    for q in output["questions"]:
        lines += [f"{q['theme']}: {q['question']}", f"  Why ask: {q['why_ask']}", f"  Strong answer: {q['strong_answer']}", ""]
    return "\n".join(lines).strip()


def save_engine_run(repo: Repository, observation: str, output: dict[str, Any], origin: str = "ai") -> int:
    run_id = repo.db.insert("engine_runs", {"title": output["title"], "signal_text": observation, "output": output, "origin": origin})
    repo.log("Engine", f"Developed an opportunity: {output['title']}", "engine_run", run_id)
    return run_id


def trend_from_engine(repo: Repository, run: dict[str, Any], category: str, momentum: str) -> int:
    out = run["output"]
    trend_id = repo.save_trend(
        TrendIn(
            name=out["title"],
            category=category,
            momentum=momentum,
            momentum_rationale="Set by the user when saving this opportunity as a trend.",
            behaviour_change=out["consumer"]["changing_behaviour"],
            drivers=out["consumer"]["adoption_drivers"],
            segment=out["consumer"]["target_customer"],
            market_implications=out["market"]["structure"],
            business_models=[m["model"] for m in out["business_models"]],
            investment_implications=out["thesis"]["core_thesis"],
        ),
        origin="user",
    )
    for item in out["companies"]:
        if repo.db.get("companies", item["company_id"]):
            repo.link_company(trend_id, item["company_id"], f"{item['fit']}: {item['reason']}")
    return trend_id


# -- without AI ---------------------------------------------------------------------------------
STANDARD_QUESTIONS = [
    "What did customers use before, and what made them switch?",
    "Show repeat purchase by monthly cohort, without discounts.",
    "What does one order contribute after every variable cost, by channel?",
    "How has customer acquisition cost changed over the last eight months?",
    "What did you try that failed, and how quickly did you stop?",
    "What would a well-funded incumbent find hardest to copy?",
    "What must be true for this to reach Rs 500 crore in revenue?",
]
STANDARD_CHECKS = [
    "Behaviour: can 20 target customers describe the problem without prompting?",
    "Frequency: how often does the need arise, and what is bought today?",
    "Price: what does the closest alternative cost per use?",
    "Economics: does one order contribute cash after fulfilment and returns?",
    "Retention: does a cohort still buy after 90 days at full price?",
    "Competition: which larger company could launch this within a year?",
]


def template_thesis(repo: Repository, company_id: int) -> tuple[str, str, dict[str, Any]]:
    """Assemble a working draft from stored records only. No AI is involved and nothing is inferred."""
    company = repo.company(company_id) or {}
    evidence = repo.evidence(company_id)
    analysis = company.get("business_analysis") or {}
    dims = company.get("dimensions") or {}
    gap = "Not available in the ledger. Add evidence or write this section."

    def claims(*kinds: str, direction: str | None = None) -> list[dict[str, Any]]:
        return [
            {"text": e["claim"], "type": e["evidence_type"], "refs": [e["ref"]]}
            for e in evidence
            if e["evidence_type"] in kinds and (direction is None or e["direction"] == direction)
        ]

    def field_text(*names: str) -> str:
        return " ".join(str(company[n]).strip() for n in names if company.get(n)) or gap

    def scored(key: str) -> list[dict[str, Any]]:
        d = dims.get(key)
        return (
            [
                {
                    "text": f"{DIMENSIONS[key][0]} scored {d['score']:g}/10: {d['reasoning']}",
                    "type": "interpretation",
                    "refs": d.get("evidence_refs") or [],
                }
            ]
            if d and d.get("reasoning")
            else []
        )

    def analysed(*keys: str) -> list[dict[str, Any]]:
        return [{"text": analysis[k]["text"], "type": analysis[k]["type"], "refs": analysis[k]["refs"]} for k in keys if k in analysis]

    sourced = config.SOURCED_TYPES
    supports, challenges = claims(*sourced, direction="supports"), claims(*sourced, direction="challenges")
    unknown = claims("unknown") + [{"text": m, "type": "unknown", "refs": []} for m in company.get("missing_information") or []]
    founders = repo.founders(company_id)
    section = {
        "executive_summary": (field_text("description"), supports[:3]),
        "company_overview": (field_text("product_offering", "funding_summary"), claims(*sourced)[:6]),
        "consumer_problem": (field_text("customer_segment"), scored("consumer_relevance")),
        "value_proposition": (field_text("positioning"), []),
        "why_now": (gap, scored("growth_signals")),
        "market_opportunity": ("Reliable market size not available. Requires further research.", scored("market_opportunity")),
        "business_model": (field_text("business_model"), analysed("revenue_streams", "pricing_strategy", "working_capital")),
        "consumer_economics": (
            "Use the economics calculator to set out assumptions.",
            analysed("contribution_margin", "gross_margin_drivers", "repeat_potential"),
        ),
        "growth_potential": (field_text("distribution_channels"), scored("scalability")),
        "competitive_landscape": (field_text("competitors"), []),
        "competitive_advantage": (field_text("differentiation", "advantages"), scored("differentiation")),
        "founder_assessment": (
            "Founders on record: " + ", ".join(f["name"] for f in founders) + ". Not assessed."
            if founders
            else "No founder information on record.",
            [],
        ),
        "key_risks": (field_text("risks"), challenges),
        "bear_case": (gap, claims("interpretation", direction="challenges")),
        "diligence_questions": ("Open questions from the ledger and the score.", unknown),
        "recommendation": ("This draft contains stored records only. Review it before drawing a conclusion.", []),
    }
    assert list(section) == list(THESIS_SECTIONS)
    content = {k: {"narrative": n, "claims": c} for k, (n, c) in section.items()}
    return "Monitor", "Default holding position for an unreviewed draft. Change it once you have formed a view.", content
