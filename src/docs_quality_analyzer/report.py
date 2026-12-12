"""Assembles and renders a per-page report.

PageReport is a plain dataclass, not a pydantic model, on purpose: Finding,
ClassifyResult, and CheckResult in models.py validate untrusted LLM
output at a boundary, but PageReport is assembled entirely from our own
already-validated data. Reaching for pydantic here would add nothing but
ceremony.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from docs_quality_analyzer.aeo import AEOResult, build_aeo_result
from docs_quality_analyzer.checks_deterministic import DeterministicResult
from docs_quality_analyzer.config import ModelPricing
from docs_quality_analyzer.cost import compute_requests_cost
from docs_quality_analyzer.llm_client import LLMCallResult
from docs_quality_analyzer.models import AEORatingLevel, AEORuleRating, Finding, MixedTypeSection, PageType
from docs_quality_analyzer.usage import TokenUsage


@dataclass
class PageReport:
    page_path: str
    model: str
    word_count: int
    findings: list[Finding] = field(default_factory=list)
    page_type: Optional[PageType] = None
    confidence: Optional[float] = None
    is_mixed_type: Optional[bool] = None
    mixed_type_sections: list[MixedTypeSection] = field(default_factory=list)
    usage: TokenUsage = field(default_factory=TokenUsage)
    cost_usd: float = 0.0
    latency_seconds: float = 0.0
    classify_validation_failed: bool = False
    check_validation_failed: bool = False
    aeo: Optional[AEOResult] = None


def build_page_report(
    page_path: str,
    model: str,
    deterministic: DeterministicResult,
    classify: LLMCallResult,
    check: Optional[LLMCallResult],
    pricing: ModelPricing,
    aeo_rules: Optional[list[dict]] = None,
    aeo_code: Optional[dict[str, AEORuleRating]] = None,
    aeo_call: Optional[LLMCallResult] = None,
    page_text: str = "",
) -> PageReport:
    """Combine Step 0, Step 1, and Step 2 results into one report.

    `check` is None when classification failed validation -- there's no
    reliable page_type to check against, so Step 2 is skipped rather
    than guessing one. Deterministic findings are still included either way.
    """
    calls = [c for c in (classify, check, aeo_call) if c is not None]
    usage = sum((c.usage for c in calls), TokenUsage())
    latency = sum(c.latency_seconds for c in calls)
    aeo = build_aeo_result(aeo_rules, aeo_code or {}, aeo_call.parsed, page_text, aeo_call.error) if aeo_call else None
    findings = list(deterministic.findings)
    if check and check.parsed:
        findings.extend(check.parsed.findings)

    classify_result = classify.parsed

    return PageReport(
        page_path=page_path,
        model=model,
        word_count=deterministic.word_count,
        findings=findings,
        page_type=classify_result.page_type if classify_result else None,
        confidence=classify_result.confidence if classify_result else None,
        is_mixed_type=classify_result.is_mixed_type if classify_result else None,
        mixed_type_sections=classify_result.mixed_type_sections if classify_result else [],
        usage=usage,
        cost_usd=compute_requests_cost([u for c in calls for u in c.usages_to_price], pricing),
        latency_seconds=latency,
        classify_validation_failed=classify.validation_failed,
        check_validation_failed=check.validation_failed if check else False,
        aeo=aeo,
    )


def to_json_dict(report: PageReport) -> dict:
    return {
        "page_path": report.page_path,
        "model": report.model,
        "word_count": report.word_count,
        "page_type": report.page_type.value if report.page_type else None,
        "confidence": report.confidence,
        "is_mixed_type": report.is_mixed_type,
        "mixed_type_sections": [s.model_dump(mode="json") for s in report.mixed_type_sections],
        "findings": [f.model_dump(mode="json") for f in report.findings],
        "usage": {
            "input_tokens": report.usage.input_tokens,
            "output_tokens": report.usage.output_tokens,
            "cache_creation_input_tokens": report.usage.cache_creation_input_tokens,
            "cache_read_input_tokens": report.usage.cache_read_input_tokens,
            "cache_applied": report.usage.cache_applied,
        },
        "cost_usd": round(report.cost_usd, 6),
        "latency_seconds": round(report.latency_seconds, 3),
        "classify_validation_failed": report.classify_validation_failed,
        "check_validation_failed": report.check_validation_failed,
        "aeo": _aeo_json(report.aeo),
    }


def _aeo_json(aeo: Optional[AEOResult]) -> Optional[dict]:
    if aeo is None:
        return None
    return {
        "score": round(aeo.score, 4) if aeo.score is not None else None,
        "points_earned": aeo.points_earned,
        "points_possible": aeo.points_possible,
        "claude_validation_failed": aeo.claude_failed,
        "claude_error": aeo.claude_error,
        "rules": [
            {
                "rule_id": r.rule_id,
                "title": r.title,
                "judged_by": r.judged_by,
                "rating": r.rating.value,
                "evidence": r.evidence,
                "explanation": r.explanation,
                "evidence_found_on_page": r.evidence_found,
            }
            for r in aeo.rules
        ],
    }


_RATING_LABEL = {
    AEORatingLevel.MEETS: "Meets",
    AEORatingLevel.PARTLY: "Partly",
    AEORatingLevel.FAILS: "Doesn't meet",
    AEORatingLevel.NOT_APPLICABLE: "N/A",
}


def _render_aeo(aeo: AEOResult) -> list[str]:
    lines = ["## AEO score"]
    if aeo.score is None:
        lines.append(
            "No overall score: Claude's ratings failed, so only the code-measured "
            f"rules are shown. Reason: {aeo.claude_error}" if aeo.claude_failed else "No rule could be rated."
        )
    else:
        lines.append(
            f"**{aeo.score:.0%}** ({aeo.points_earned:g} of {aeo.points_possible:g} points; "
            "meets = 1, partly = 0.5, doesn't meet = 0, N/A not counted)"
        )
    lines.append("")
    lines.append("| Rule | Rating | Judged by | Why |")
    lines.append("|---|---|---|---|")
    for r in aeo.rules:
        why = r.explanation.replace("|", "\\|").replace("\n", " ")
        if r.evidence:
            evidence = r.evidence.replace("|", "\\|").replace("\n", " ")
            why += f' Evidence: "{evidence}"'
            if not r.evidence_found:
                why += " **(quote not found on the page)**"
        lines.append(f"| {r.title} | {_RATING_LABEL[r.rating]} | {r.judged_by.replace('_', ' ')} | {why} |")
    lines.append("")
    return lines


def render_markdown(report: PageReport) -> str:
    lines = [f"# Docs Quality Analyzer report: {report.page_path}", ""]

    if report.page_type:
        confidence_pct = f"{report.confidence:.0%}" if report.confidence is not None else "unknown"
        lines.append(f"**Type:** {report.page_type.value} (confidence: {confidence_pct})")
    else:
        lines.append("**Type:** could not be determined (classification failed validation)")

    if report.is_mixed_type:
        lines.append("**Mixed type:** yes")
        for section in report.mixed_type_sections:
            lines.append(f"- \"{section.heading}\" reads as {section.belongs_to_type.value}")
    elif report.is_mixed_type is False:
        lines.append("**Mixed type:** no")

    lines.append(f"**Word count:** {report.word_count}")
    lines.append("")

    lines.append("## Findings")
    if not report.findings:
        lines.append("No findings.")
    else:
        for f in report.findings:
            lines.append(f"### [{f.severity.value}] {f.rule_id} -- {f.location}")
            lines.append(f"> {f.excerpt}")
            lines.append("")
            lines.append(f.explanation)
            lines.append(f"**Suggested fix:** {f.suggested_fix}")
            lines.append("")

    if report.aeo is not None:
        lines.extend(_render_aeo(report.aeo))

    lines.append("## Cost and usage")
    lines.append(f"- Model: {report.model}")
    lines.append(
        f"- Input tokens: {report.usage.input_tokens} "
        f"(cache write: {report.usage.cache_creation_input_tokens}, "
        f"cache read: {report.usage.cache_read_input_tokens})"
    )
    lines.append(f"- Output tokens: {report.usage.output_tokens}")
    lines.append(f"- Cache applied: {'yes' if report.usage.cache_applied else 'no'}")
    lines.append(f"- Estimated cost: ${report.cost_usd:.6f}")
    lines.append(f"- Latency: {report.latency_seconds:.2f}s")

    if report.classify_validation_failed or report.check_validation_failed or (report.aeo and report.aeo.claude_failed):
        lines.append("")
        lines.append(
            "**Note:** at least one step's response failed schema validation "
            "twice (original call + one retry) and was recorded as a failure."
        )

    return "\n".join(lines) + "\n"
