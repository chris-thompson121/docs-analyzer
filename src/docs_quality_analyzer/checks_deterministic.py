"""Step 0: checks a Markdown page can answer without calling Claude.

These run first and never touch the network. Each one is cheaply and
reliably decidable by code -- counting words, matching a regex, walking
heading levels -- so spending a model call on "is this code block
missing a language tag" would be slower, costlier, and no more accurate
than a regex. Keeping them here leaves the model free for judgments that
actually need it, like whether a page reads as a tutorial or a reference.

Design decision: a single fence mask is computed once per page and
shared by every check (see _compute_fence_mask), rather than each check
re-deriving "am I inside a code block" on its own. That both avoids
duplicated state-tracking and fixes a real failure mode: without it, a
shell comment ("# do this") or a numbered step inside an example code
block would be misread as a heading or a documentation step.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from docs_quality_analyzer.models import Finding, Severity

MAX_SENTENCE_WORDS = 35

_HEADING_RE = re.compile(r"^(#{1,6})\s*(.*)$")
_FENCE_RE = re.compile(r"^(```|~~~)(\S*)")
_ORDERED_ITEM_RE = re.compile(r"^\s*\d+[.)]\s+(.*)$")
_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_MULTI_ACTION_JOIN_RE = re.compile(r"\band then\b|,\s*and\b", re.IGNORECASE)

_BARE_LINK_PHRASES = {"click here", "here", "this link", "link", "read more", "learn more"}


@dataclass
class DeterministicResult:
    word_count: int
    findings: list[Finding] = field(default_factory=list)


def run_deterministic_checks(text: str) -> DeterministicResult:
    lines = text.splitlines()
    fence_mask = _compute_fence_mask(lines)

    findings: list[Finding] = []
    findings.extend(_check_headings(lines, fence_mask))
    findings.extend(_check_code_fence_languages(lines))
    findings.extend(_check_long_sentences(lines, fence_mask))
    findings.extend(_check_bare_links(lines, fence_mask))
    findings.extend(_check_multi_action_steps(lines, fence_mask))

    word_count = len(re.findall(r"\S+", text))
    return DeterministicResult(word_count=word_count, findings=findings)


def _compute_fence_mask(lines: list[str]) -> list[bool]:
    """Return, per line, whether that line is a fence delimiter or inside one."""
    mask = []
    in_fence = False
    for line in lines:
        if _FENCE_RE.match(line.strip()):
            in_fence = not in_fence
            mask.append(True)
        else:
            mask.append(in_fence)
    return mask


def _check_headings(lines: list[str], fence_mask: list[bool]) -> list[Finding]:
    findings = []
    previous_level = 0
    for i, line in enumerate(lines):
        if fence_mask[i]:
            continue
        match = _HEADING_RE.match(line)
        if not match:
            continue
        level = len(match.group(1))
        heading_text = match.group(2).strip()
        line_no = i + 1
        if not heading_text:
            findings.append(
                Finding(
                    rule_id="empty-heading",
                    severity=Severity.ERROR,
                    location=f"line {line_no}",
                    excerpt=line.strip() or "(blank)",
                    explanation="A heading has no text.",
                    suggested_fix="Give the heading descriptive text or remove it.",
                )
            )
            continue
        if previous_level and level > previous_level + 1:
            findings.append(
                Finding(
                    rule_id="skipped-heading-level",
                    severity=Severity.WARNING,
                    location=f"line {line_no}",
                    excerpt=heading_text,
                    explanation=(
                        f"Heading level jumps from H{previous_level} to H{level}, "
                        "skipping a level."
                    ),
                    suggested_fix=f"Use H{previous_level + 1} here, or restructure the sections.",
                )
            )
        previous_level = level
    return findings


def _check_code_fence_languages(lines: list[str]) -> list[Finding]:
    findings = []
    fence_open = False
    for i, line in enumerate(lines):
        match = _FENCE_RE.match(line.strip())
        if not match:
            continue
        if not fence_open:
            language = match.group(2)
            if not language:
                findings.append(
                    Finding(
                        rule_id="code-block-missing-language",
                        severity=Severity.SUGGESTION,
                        location=f"line {i + 1}",
                        excerpt=line.strip(),
                        explanation="This code block has no language tag.",
                        suggested_fix="Add a language after the opening fence, e.g. ```python.",
                    )
                )
        fence_open = not fence_open
    return findings


def _check_long_sentences(lines: list[str], fence_mask: list[bool]) -> list[Finding]:
    findings = []
    for i, line in enumerate(lines):
        if fence_mask[i] or not line.strip():
            continue
        for sentence in _SENTENCE_SPLIT_RE.split(line.strip()):
            word_count = len(sentence.split())
            if word_count > MAX_SENTENCE_WORDS:
                findings.append(
                    Finding(
                        rule_id="long-sentence",
                        severity=Severity.SUGGESTION,
                        location=f"line {i + 1}",
                        excerpt=sentence,
                        explanation=(
                            f"This sentence is {word_count} words; over "
                            f"{MAX_SENTENCE_WORDS} is hard to follow."
                        ),
                        suggested_fix="Split it into two sentences.",
                    )
                )
    return findings


def _check_bare_links(lines: list[str], fence_mask: list[bool]) -> list[Finding]:
    findings = []
    for i, line in enumerate(lines):
        if fence_mask[i]:
            continue
        for link_text, _url in _LINK_RE.findall(line):
            if link_text.strip().lower() in _BARE_LINK_PHRASES:
                findings.append(
                    Finding(
                        rule_id="bare-link-text",
                        severity=Severity.WARNING,
                        location=f"line {i + 1}",
                        excerpt=link_text,
                        explanation="Link text like this doesn't describe the destination out of context.",
                        suggested_fix="Use link text that names what the reader will get, e.g. 'see the API reference'.",
                    )
                )
    return findings


def _check_multi_action_steps(lines: list[str], fence_mask: list[bool]) -> list[Finding]:
    """Flag numbered steps that look like they pack in more than one action.

    Heuristic only, as the project's rules specify: it counts
    sentence-ending punctuation and "and"/"and then" joins inside the
    item. It will miss some real multi-action steps and occasionally
    flag a step that's genuinely fine -- it's a cheap signal to have a
    human review, not a verdict.
    """
    findings = []
    for i, line in enumerate(lines):
        if fence_mask[i]:
            continue
        match = _ORDERED_ITEM_RE.match(line)
        if not match:
            continue
        item_text = match.group(1).strip()
        sentence_count = len([s for s in _SENTENCE_SPLIT_RE.split(item_text) if s.strip()])
        has_and_join = bool(_MULTI_ACTION_JOIN_RE.search(item_text))
        if sentence_count > 1 or has_and_join:
            findings.append(
                Finding(
                    rule_id="multiple-actions-per-step",
                    severity=Severity.SUGGESTION,
                    location=f"line {i + 1}",
                    excerpt=item_text,
                    explanation="This step looks like it asks the reader to do more than one thing.",
                    suggested_fix="Split this into separate numbered steps, one action each.",
                )
            )
    return findings
