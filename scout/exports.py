"""CSV, Markdown and PDF exports."""

from __future__ import annotations

import csv
import html
import io
import re
from datetime import date
from typing import Any

from . import config
from .ai.schemas import THESIS_SECTIONS
from .repository import Repository


def _cell(value: Any) -> Any:
    """Flatten lists and stop spreadsheet apps from running text as a formula."""
    if isinstance(value, (list, tuple)):
        value = "; ".join(str(v) for v in value)
    if value is None:
        return ""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def to_csv(rows: list[dict[str, Any]], columns: dict[str, str]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(columns.values())
    for row in rows:
        writer.writerow([_cell(row.get(c)) for c in columns])
    return buffer.getvalue().encode("utf-8-sig")


COMPANY_COLUMNS = {
    "name": "Company",
    "website": "Website",
    "description": "Description",
    "category": "Category",
    "subcategory": "Subcategory",
    "geography": "Geography",
    "founding_year": "Founding year",
    "founders": "Founders",
    "business_model": "Business model",
    "customer_segment": "Customer segment",
    "product_offering": "Products",
    "distribution_channels": "Distribution",
    "funding_stage": "Funding stage",
    "funding_summary": "Funding summary",
    "known_investors": "Known investors",
    "competitors": "Competitors",
    "stage_fit": "Stage fit",
    "sources": "Source links",
}


def companies_csv(repo: Repository, company_ids: list[int] | None = None) -> bytes:
    rows = repo.companies(company_ids=company_ids, sort="Name")
    for row in rows:
        row["founders"] = [f["name"] for f in repo.founders(row["id"])]
        row["sources"] = list(dict.fromkeys(e["source_url"] for e in repo.evidence(row["id"]) if e["source_url"]))
    return to_csv(rows, COMPANY_COLUMNS)


def radar_csv(rows: list[dict[str, Any]]) -> bytes:
    from .scoring import DIMENSIONS

    flat = []
    for row in rows:
        dims = row.get("dimensions") or {}
        flat.append({**row, **{k: (dims.get(k) or {}).get("score") for k in DIMENSIONS}})
    columns = {
        "name": "Company",
        "category": "Category",
        "stage_fit": "Stage fit",
        "funding_stage": "Funding stage",
        "overall": "Preliminary score /100",
        "confidence": "Confidence",
        "score_origin": "Score origin",
        **{k: f"{v[0]} /10" for k, v in DIMENSIONS.items()},
        "missing_information": "Missing information",
        "pipeline_stage": "Pipeline stage",
        "website": "Website",
    }
    return to_csv(flat, columns)


def trends_csv(repo: Repository) -> bytes:
    rows = repo.trends()
    for row in rows:
        ledger = repo.evidence(trend_id=row["id"])
        row["supporting_text"] = [e["claim"] for e in ledger if e["direction"] == "supports"]
        row["challenging_text"] = [e["claim"] for e in ledger if e["direction"] == "challenges"]
        row["companies"] = [c["name"] for c in repo.trend_companies(row["id"])]
        row["sources"] = list(dict.fromkeys(e["source_url"] for e in ledger if e["source_url"]))
    return to_csv(
        rows,
        {
            "name": "Trend",
            "category": "Category",
            "momentum": "Momentum",
            "behaviour_change": "Behaviour change",
            "drivers": "Drivers",
            "segment": "Target segment",
            "supporting_text": "Supporting evidence",
            "challenging_text": "Challenging evidence",
            "market_implications": "Market implications",
            "business_models": "Potential business models",
            "companies": "Companies",
            "investment_implications": "Investment implications",
            "market_size_note": "Market size",
            "sources": "Source links",
        },
    )


def pipeline_csv(repo: Repository) -> bytes:
    return to_csv(
        repo.pipeline(),
        {
            "name": "Company",
            "category": "Category",
            "stage": "Stage",
            "priority": "Priority",
            "research_status": "Research status",
            "founders": "Founders",
            "overall": "Preliminary score /100",
            "next_step": "Next step",
            "follow_up_date": "Follow-up date",
            "meeting_date": "Meeting date",
            "interaction_count": "Interactions logged",
            "notes": "Notes",
        },
    )


def signals_csv(repo: Repository) -> bytes:
    return to_csv(
        repo.signals(),
        {
            "headline": "Headline",
            "publisher": "Source",
            "url": "Link",
            "published_date": "Published",
            "retrieved_date": "Retrieved",
            "category": "Category",
            "summary": "Summary",
            "why_it_matters": "Why it matters",
            "relevance": "Relevance /100",
            "trend_name": "Trend",
            "origin": "Origin",
        },
    )


# -- memo ---------------------------------------------------------------------------------------
ORIGIN_LABEL = {
    "seed": "Drafted with AI assistance from public sources for the initial research dataset",
    "ai": "Generated with Claude from the evidence ledger",
    "user": "Written or edited by the user",
    "template": "Assembled from the evidence ledger without AI",
}


def memo_data(repo: Repository, thesis: dict[str, Any]) -> dict[str, Any]:
    company = repo.company(thesis["company_id"]) or {}
    evidence = {e["ref"]: e for e in repo.evidence()}
    challenge = repo.challenge(thesis["id"])
    used: list[str] = []

    def note(refs: list[str]) -> list[str]:
        for r in refs:
            if r in evidence and r not in used:
                used.append(r)
        return [r for r in refs if r in evidence]

    sections = []
    for key, title in THESIS_SECTIONS.items():
        body = (thesis["content"] or {}).get(key) or {}
        claims = [{**c, "refs": note(c.get("refs") or [])} for c in body.get("claims") or []]
        sections.append({"key": key, "title": title, "narrative": body.get("narrative") or "", "claims": claims})
    challenges = []
    for item in ((challenge or {}).get("content") or {}).get("challenges", []):
        challenges.append({**item, "refs": note(item.get("refs") or [])})
    return {
        "company": company,
        "thesis": thesis,
        "sections": sections,
        "challenge": (challenge or {}).get("content"),
        "challenges": challenges,
        "evidence": [evidence[r] for r in used],
    }


def _source_line(e: dict[str, Any]) -> str:
    if not e.get("source_url"):
        return ""
    when = e["published_date"] or "date unavailable"
    return f"{e['publisher']}, “{e['source_title']}”, {when}"


def thesis_markdown(repo: Repository, thesis: dict[str, Any]) -> str:
    memo = memo_data(repo, thesis)
    company = memo["company"]
    score = f"{company['overall']:.1f}/100 ({company['confidence']} confidence)" if company.get("overall") is not None else "Not scored"
    lines = [
        f"# {company['name']}: preliminary investment thesis",
        "",
        f"**Conclusion:** {thesis['conclusion']}  ",
        f"**Category:** {company['category']}  ",
        f"**Preliminary score:** {score}  ",
        f"**Version:** {thesis['version']} ({ORIGIN_LABEL.get(thesis['origin'], thesis['origin'])})  ",
        f"**Prepared:** {thesis['created_at'][:10]}",
        "",
        f"> {config.SEED_DISCLAIMER}" if thesis["origin"] == "seed" else "> Preliminary analysis for discussion. Not investment advice.",
        "",
    ]
    for number, sec in enumerate(memo["sections"], 1):
        lines += [f"## {number}. {sec['title']}", ""]
        if sec["narrative"]:
            lines += [sec["narrative"], ""]
        for c in sec["claims"]:
            refs = f" [{', '.join(c['refs'])}]" if c["refs"] else ""
            lines.append(f"- {c['text']}{refs} *({config.EVIDENCE_TYPES[c['type']]})*")
        lines.append("")
    if memo["challenge"]:
        lines += ["## Investment committee challenge", "", memo["challenge"].get("verdict", ""), ""]
        for c in memo["challenges"]:
            refs = f" [{', '.join(c['refs'])}]" if c["refs"] else ""
            lines.append(f"- **{c['area']} ({c['severity']}):** {c['challenge']}{refs} Test: {c['resolving_test']}")
        lines.append("")
    if memo["evidence"]:
        lines += ["## Evidence cited", ""]
        for e in memo["evidence"]:
            src = f" [{_source_line(e)}]({e['source_url']})" if e["source_url"] else ""
            lines.append(f"- **{e['ref']}** ({config.EVIDENCE_TYPES[e['evidence_type']]}): {e['claim']}{src}")
        lines.append("")
    return "\n".join(lines)


def _pdf_text(value: str) -> str:
    """Escape for ReportLab markup and map characters that the built-in PDF fonts cannot draw."""
    for old, new in (
        ("₹", "Rs "),
        ("→", "to"),
        ("≥", "at least "),
        ("≤", "at most "),
        ("−", "-"),
        ("≈", "about "),
        ("×", "x"),
        ("\u202f", " "),
    ):
        value = value.replace(old, new)
    value = re.sub(r"Rs {2,}", "Rs ", value)
    return html.escape(value.encode("cp1252", "replace").decode("cp1252"), quote=False)


def thesis_pdf(repo: Repository, thesis: dict[str, Any]) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle

    memo = memo_data(repo, thesis)
    company = memo["company"]
    ink, muted, rule, navy = (colors.HexColor(c) for c in ("#1b2430", "#5b6675", "#d8dde4", "#14213d"))
    base = ParagraphStyle("base", fontName="Helvetica", fontSize=9.4, leading=13.6, textColor=ink, alignment=TA_LEFT)
    small = ParagraphStyle("small", parent=base, fontSize=7.8, leading=10.8, textColor=muted)
    h1 = ParagraphStyle("h1", parent=base, fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=navy)
    h2 = ParagraphStyle(
        "h2",
        parent=base,
        fontName="Helvetica-Bold",
        fontSize=11.5,
        leading=15,
        spaceBefore=11,
        spaceAfter=4,
        textColor=navy,
        keepWithNext=1,
    )
    bullet = ParagraphStyle("bullet", parent=base, leftIndent=11, bulletIndent=1, spaceAfter=2.6)
    width = A4[0] - 40 * mm

    def footer(canvas: Any, doc: Any) -> None:
        canvas.saveState()
        canvas.setStrokeColor(rule)
        canvas.line(20 * mm, 15 * mm, A4[0] - 20 * mm, 15 * mm)
        canvas.setFont("Helvetica", 7.4)
        canvas.setFillColor(muted)
        canvas.drawString(20 * mm, 11 * mm, f"{config.APP_NAME}  |  Preliminary analysis, not investment advice")
        canvas.drawRightString(A4[0] - 20 * mm, 11 * mm, f"Page {doc.page}")
        canvas.restoreState()

    out = io.BytesIO()
    doc = BaseDocTemplate(
        out,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=21 * mm,
        title=f"{company['name']}: preliminary investment thesis",
        author=config.APP_NAME,
    )
    doc.addPageTemplates(
        PageTemplate(
            id="memo",
            onPage=footer,
            frames=[
                Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
            ],
        )
    )
    p = lambda text, style=base, **kw: Paragraph(text, style, **kw)  # noqa: E731
    score = (
        f"{company['overall']:.1f} / 100, {company['confidence'].lower()} confidence"
        if company.get("overall") is not None
        else "Not scored"
    )
    facts = [
        ("Conclusion", thesis["conclusion"]),
        ("Category", company["category"]),
        ("Stage", company.get("funding_stage") or "Unavailable"),
        ("Preliminary score", score),
        ("Version", f"{thesis['version']}, {thesis['created_at'][:10]}"),
    ]
    table = Table([[p(_pdf_text(k), small), p(_pdf_text(v))] for k, v in facts], colWidths=[34 * mm, width - 34 * mm])
    table.setStyle(
        TableStyle(
            [
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, rule),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    disclaimer = (
        config.SEED_DISCLAIMER
        if thesis["origin"] == "seed"
        else f"{ORIGIN_LABEL.get(thesis['origin'], '')}. Preliminary analysis for discussion, not investment advice."
    )
    story: list[Any] = [
        p("PRELIMINARY INVESTMENT THESIS", small),
        p(_pdf_text(company["name"]), h1),
        Spacer(1, 6),
        table,
        Spacer(1, 6),
        p(_pdf_text(disclaimer), small),
    ]

    def claim(c: dict[str, Any], text: str) -> Paragraph:
        refs = f" [{', '.join(c['refs'])}]" if c["refs"] else ""
        tag = f' <font size="7.4" color="#5b6675">{_pdf_text(refs)} {config.EVIDENCE_TYPES[c["type"]]}</font>'
        return p(text + tag, bullet, bulletText="•")

    for number, sec in enumerate(memo["sections"], 1):
        story.append(p(f"{number}. {_pdf_text(sec['title'])}", h2))
        if sec["narrative"]:
            story += [p(_pdf_text(sec["narrative"])), Spacer(1, 3)]
        story += [claim(c, _pdf_text(c["text"])) for c in sec["claims"]]
    if memo["challenge"]:
        story += [p("Investment committee challenge", h2), p(_pdf_text(memo["challenge"].get("verdict", ""))), Spacer(1, 3)]
        for c in memo["challenges"]:
            story.append(
                claim(
                    c,
                    f"<b>{_pdf_text(c['area'])} ({c['severity']}).</b> {_pdf_text(c['challenge'])} "
                    f"<i>Test: {_pdf_text(c['resolving_test'])}</i>",
                )
            )
    if memo["evidence"]:
        story.append(p("Evidence cited", h2))
        for e in memo["evidence"]:
            src = ""
            if e["source_url"]:
                src = f'<br/><link href="{html.escape(e["source_url"], quote=True)}"><u>{_pdf_text(_source_line(e))}</u></link>'
            story.append(
                p(f"<b>{e['ref']}</b> {_pdf_text(e['claim'])}{src}", ParagraphStyle("ev", parent=small, spaceAfter=4, splitLongWords=1))
            )
    doc.build(story)
    return out.getvalue()


def file_slug(name: str) -> str:
    return (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "export") + f"-{date.today().isoformat()}"
