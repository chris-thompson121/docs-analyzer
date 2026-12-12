"""AEO (answer engine optimization) scoring: code-measured rules and the page score.

rules/aeo.yaml tags each rule as judged by code, by Claude, or not
applicable to a Markdown file. This module measures the code-judged rules
(no API call, same as Step 0), merges them with Claude's ratings, and
turns the result into one score.

Scoring: meets = 1, partly = 0.5, fails = 0. A rule rated not_applicable,
whether in the rules file or by Claude for a given page, is left out of
both the points earned and the points possible. The score is
earned / possible, as 0-100%. Every number traces back to a per-rule
rating with its evidence, so a reader can see exactly why a page scored
what it did.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from docs_quality_analyzer.checks_deterministic import _HEADING_RE, _compute_fence_mask
from docs_quality_analyzer.models import AEOAssessment, AEORatingLevel, AEORuleRating

POINTS = {AEORatingLevel.MEETS: 1.0, AEORatingLevel.PARTLY: 0.5, AEORatingLevel.FAILS: 0.0}

# Words ending in "ing" that are nouns or prepositions in headings, not
# gerund verb forms ("Monitoring overview", "Pricing").
GERUND_ALLOWLIST = {
    "anything", "billing", "during", "everything", "logging", "monitoring",
    "networking", "nothing", "onboarding", "pricing", "something", "string",
    "thing", "tracing", "troubleshooting",
}

_INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
_BOLD_RE = re.compile(r"\*\*(?=\S)[^*\n]+?(?<=\S)\*\*|__(?=\S)[^_\n]+?(?<=\S)__")
_ITALIC_STAR_RE = re.compile(r"(?<![*\w])\*(?=[^\s*])[^*\n]+?(?<=[^\s*])\*(?![*\w])")
_ITALIC_UNDERSCORE_RE = re.compile(r"(?<![_\w])_(?=[^\s_])[^_\n]+?(?<=[^\s_])_(?![_\w])")
_UNDERLINE_RE = re.compile(r"<u>.*?</u>", re.IGNORECASE)
_NON_PROSE_LINE_RE = re.compile(r"^\s*([-*+]\s|\d+[.)]\s|\||#|>|<|!\[|---|\*\*\*|===)")
_MARKUP_LINK_RE = re.compile(r"\]\([^)]*\)")


@dataclass
class AEORuleResult:
    rule_id: str
    title: str
    judged_by: str  # "code", "claude", or "not_applicable"
    rating: AEORatingLevel
    evidence: str = ""
    explanation: str = ""
    # False when Claude's quote isn't actually on the page. Code-measured
    # evidence is taken from the page, so it's always found.
    evidence_found: bool = True


@dataclass
class AEOResult:
    rules: list[AEORuleResult] = field(default_factory=list)
    claude_failed: bool = False
    claude_error: Optional[str] = None  # why Claude's ratings failed, when they did

    @property
    def points_possible(self) -> float:
        return float(sum(1 for r in self.rules if r.rating in POINTS))

    @property
    def points_earned(self) -> float:
        return sum(POINTS[r.rating] for r in self.rules if r.rating in POINTS)

    @property
    def score(self) -> Optional[float]:
        """0.0-1.0, or None if no rule could be rated (or Claude's ratings failed)."""
        if self.claude_failed or not self.points_possible:
            return None
        return self.points_earned / self.points_possible


def _level(count: float, meets_max: float, partly_max: float) -> AEORatingLevel:
    if count <= meets_max:
        return AEORatingLevel.MEETS
    if count <= partly_max:
        return AEORatingLevel.PARTLY
    return AEORatingLevel.FAILS


def _downgrade(level: AEORatingLevel) -> AEORatingLevel:
    return AEORatingLevel.FAILS if level != AEORatingLevel.MEETS else AEORatingLevel.PARTLY


def _prose_lines(lines: list[str], fence_mask: list[bool]) -> list[str]:
    """Lines outside code blocks, with inline code removed."""
    return [_INLINE_CODE_RE.sub("", line) for i, line in enumerate(lines) if not fence_mask[i]]


def _headings(lines: list[str], fence_mask: list[bool]) -> list[str]:
    headings = []
    for i, line in enumerate(lines):
        if fence_mask[i]:
            continue
        match = _HEADING_RE.match(line)
        if match and match.group(2).strip():
            headings.append(match.group(2).strip())
    return headings


def measure_gerund_headings(lines: list[str], fence_mask: list[bool], thresholds: dict) -> AEORuleRating:
    headings = _headings(lines, fence_mask)
    if not headings:
        return AEORuleRating(evidence="", explanation="The page has no headings.", rating=AEORatingLevel.NOT_APPLICABLE)
    gerund = []
    for heading in headings:
        first = re.sub(r"[^\w-]", "", heading.split()[0]).lower()
        if first.endswith("ing") and len(first) > 4 and first not in GERUND_ALLOWLIST:
            gerund.append(heading)
    ratio = len(gerund) / len(headings)
    rating = _level(ratio, thresholds["meets_max_ratio"], thresholds["partly_max_ratio"])
    return AEORuleRating(
        evidence=gerund[0] if gerund else "",
        explanation=f"{len(gerund)} of {len(headings)} headings start with an -ing verb form.",
        rating=rating,
    )


def measure_emphasis(lines: list[str], fence_mask: list[bool], word_count: int, thresholds: dict) -> AEORuleRating:
    italic_spans: list[str] = []
    bold_count = 0
    for line in _prose_lines(lines, fence_mask):
        if re.match(r"^\s*[-*+]\s", line):  # a bullet marker isn't emphasis
            line = re.sub(r"^\s*[-*+]\s", "", line)
        bold_count += len(_BOLD_RE.findall(line))
        without_bold = _BOLD_RE.sub("", _MARKUP_LINK_RE.sub("]", line))
        italic_spans += _ITALIC_STAR_RE.findall(without_bold)
        italic_spans += _ITALIC_UNDERSCORE_RE.findall(without_bold)
        italic_spans += _UNDERLINE_RE.findall(without_bold)

    rating = _level(len(italic_spans), thresholds["max_italic_spans_for_meets"], thresholds["max_italic_spans_for_partly"])
    bold_per_100 = bold_count * 100 / word_count if word_count else 0.0
    heavy_bold = bold_per_100 > thresholds["max_bold_per_100_words"]
    if heavy_bold:
        rating = _downgrade(rating)
    explanation = f"{len(italic_spans)} italic or underlined spans; {bold_count} bold spans ({bold_per_100:.1f} per 100 words)."
    if heavy_bold:
        explanation += " Bold is used more than the rule allows."
    return AEORuleRating(evidence=italic_spans[0] if italic_spans else "", explanation=explanation, rating=rating)


def measure_paragraphs(lines: list[str], fence_mask: list[bool], thresholds: dict) -> AEORuleRating:
    paragraphs: list[str] = []
    current: list[str] = []
    for i, line in enumerate(lines):
        is_prose = not fence_mask[i] and line.strip() and not _NON_PROSE_LINE_RE.match(line)
        if is_prose:
            current.append(line.strip())
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))

    if not paragraphs:
        return AEORuleRating(evidence="", explanation="The page has no prose paragraphs.", rating=AEORatingLevel.NOT_APPLICABLE)
    limit = thresholds["long_paragraph_words"]
    long_ones = [p for p in paragraphs if len(p.split()) > limit]
    rating = _level(len(long_ones), thresholds["meets_max_long"], thresholds["partly_max_long"])
    longest = max(paragraphs, key=lambda p: len(p.split()))
    return AEORuleRating(
        evidence=longest if long_ones else "",
        explanation=(
            f"{len(long_ones)} of {len(paragraphs)} paragraphs are over {limit} words; "
            f"the longest is {len(longest.split())} words."
        ),
        rating=rating,
    )


def measure_code_rules(text: str, aeo_rules: list[dict], word_count: int) -> dict[str, AEORuleRating]:
    """Measure every rule in the rules file whose judged_by is `code`."""
    lines = text.splitlines()
    fence_mask = _compute_fence_mask(lines)
    measures = {
        "aeo-no-gerund-headings": lambda t: measure_gerund_headings(lines, fence_mask, t),
        "aeo-bold-emphasis": lambda t: measure_emphasis(lines, fence_mask, word_count, t),
        "aeo-short-paragraphs": lambda t: measure_paragraphs(lines, fence_mask, t),
    }
    results = {}
    for rule in aeo_rules:
        if rule["judged_by"] != "code":
            continue
        if rule["id"] not in measures:
            raise ValueError(f"rules/aeo.yaml marks {rule['id']} as judged_by: code, but no measurement exists for it.")
        results[rule["id"]] = measures[rule["id"]](rule["thresholds"])
    return results


def _normalize_for_match(text: str) -> str:
    """Reduce Markdown to the words a reader sees, for comparing quotes with the page."""
    text = re.sub(r"!?\[([^\]\n]*)\]\([^)\n]*\)", r" \1 ", text)  # [text](url) and images -> text, one line at most
    text = re.sub(r"<[^>\n]+>", " ", text)  # HTML tags, one line at most
    # Heading, list, and blockquote markers, wherever they appear: a quote may
    # run several lines together, so its markers end up mid-line.
    text = re.sub(r"(^|\s)(#{1,6}|[-*+]|\d+[.)]|>)(?=\s)", " ", text)
    text = re.sub(r"[*_`|\[\]]|!(?=\[)", " ", text)  # emphasis, code, table pipes, stray link brackets
    text = re.sub(r"[\u2018\u2019]", "'", re.sub(r"[\u201c\u201d]", '"', text))
    text = re.sub(r"[\u2013\u2014]", "-", text)
    text = re.sub(r"\s+([,.;:!?)])", r"\1", text)  # removing markup can leave "word ," behind
    return re.sub(r"\s+", " ", text).strip().lower()


# Claude sometimes cites several headings or list items in one quote,
# joined with " / " -- each part is checked on its own.
_QUOTE_PART_SEPARATOR = re.compile(r"\s+/\s+")


def evidence_is_on_page(evidence: str, page_text: str) -> bool:
    """Whether a quote appears on the page, ignoring whitespace, case, and Markdown markup.

    The prompt asks for an exact quote. Checking it is cheap, and a quote
    that isn't on the page is the clearest sign a rating wasn't grounded
    in the text. A quote that stitches together several items with " / "
    passes if every item is on the page.
    """
    page = _normalize_for_match(page_text)
    parts = _QUOTE_PART_SEPARATOR.split(evidence.strip().rstrip("\u2026"))
    return all(_normalize_for_match(part) in page for part in parts if _normalize_for_match(part))


def build_aeo_result(
    aeo_rules: list[dict],
    code_ratings: dict[str, AEORuleRating],
    assessment: Optional[AEOAssessment],
    page_text: str = "",
    claude_error: Optional[str] = None,
) -> AEOResult:
    """Merge code and Claude ratings, in the rules file's order.

    `assessment` is None when Claude's ratings failed validation twice;
    the code-measured rules still appear, but no overall score is given,
    since a score over only some rules would read as a full one.
    """
    result = AEOResult(claude_failed=assessment is None, claude_error=claude_error if assessment is None else None)
    for rule in aeo_rules:
        judged_by = rule["judged_by"]
        if judged_by == "not_applicable":
            rating = AEORuleRating(evidence="", explanation=rule["why"].strip(), rating=AEORatingLevel.NOT_APPLICABLE)
        elif judged_by == "code":
            rating = code_ratings[rule["id"]]
        elif assessment is not None:
            rating = assessment.ratings[rule["id"]]
        else:
            continue
        result.rules.append(
            AEORuleResult(
                rule_id=rule["id"],
                title=rule["title"],
                judged_by=judged_by,
                rating=rating.rating,
                evidence=rating.evidence,
                explanation=rating.explanation,
                evidence_found=judged_by != "claude" or evidence_is_on_page(rating.evidence, page_text),
            )
        )
    return result
