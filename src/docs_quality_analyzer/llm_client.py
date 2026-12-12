"""Calls Claude to classify a page's Diataxis type and check it against rules.

Both steps use structured outputs: the JSON schema from schemas.py goes in
`output_config.format`, and the API constrains Claude's reply to JSON that
matches it. That guarantees the response is *shaped* like the schema; it
doesn't guarantee the values make sense (a confidence of 7, which the
schema can't rule out because structured outputs don't support
`minimum`/`maximum`). Pydantic validation is the second line of defense
for that, independent of the first.

Why not forced tool use (`tool_choice: {"type": "tool"}`)? An earlier
version did that. Claude Sonnet 5.5 and Opus 5.5 reject forced tool use
with a 400 error, and Anthropic's docs point to structured outputs as the
replacement. Structured outputs work on every model.

On a validation failure, the error is sent back to Claude in a follow-up
user message and the call is retried exactly once -- this tool never
silently loops on a bad response. A second failure is recorded on the
result (validation_failed=True, with the reason in `error`) rather than
raised, so one bad page doesn't stop a batch run. Two cases skip the
retry because repeating the same request wouldn't help: a refusal and a
response cut off at max_tokens.

The shared instructions + rules go in the system prompt behind a single
cache_control breakpoint. Across a batch run, every call for the same step
sends the identical schema and system text, varying only the page text in
the user message -- that's what makes the cache hit from the second page
onward.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from pydantic import BaseModel, ValidationError

from docs_quality_analyzer.models import AEOAssessment, CheckResult, ClassifyResult, PageType
from docs_quality_analyzer.prompts import build_aeo_system, build_check_system, build_classify_system
from docs_quality_analyzer.rules_loader import claude_rated_aeo_rules, load_aeo_rules
from docs_quality_analyzer.schemas import CHECK_SCHEMA, CLASSIFY_SCHEMA, build_aeo_schema
from docs_quality_analyzer.usage import TokenUsage

# Claude Haiku 5.5, Sonnet 5.5, and Opus 5.5 think by default, and thinking
# tokens count toward max_tokens alongside the JSON answer. These are
# ceilings, not targets (billing is for tokens actually used); they're set
# well above observed use so a long think can't cut the JSON off. An AEO
# limit of 4096 did exactly that: ~3,000 thinking tokens + ~1,000 of JSON.
CLASSIFY_MAX_TOKENS = 4096
CHECK_MAX_TOKENS = 16000
AEO_MAX_TOKENS = 16000

# stop_reasons where the output may not match the schema and a retry of the
# same request wouldn't fix it.
_NO_RETRY_STOP_REASONS = {
    "refusal": "Claude declined to answer (stop_reason: refusal).",
    "max_tokens": "The response was cut off at max_tokens before the JSON was complete.",
}


@dataclass
class LLMCallResult:
    model: str
    parsed: Optional[BaseModel]
    usage: TokenUsage
    latency_seconds: float
    validation_failed: bool
    error: Optional[str] = None
    # One entry per API request (two when the call was retried). Cost must
    # be computed per request -- see cost.compute_requests_cost.
    request_usages: list[TokenUsage] = field(default_factory=list)

    @property
    def usages_to_price(self) -> list[TokenUsage]:
        """Per-request usage when known; the total otherwise (a result built without the client)."""
        return self.request_usages or [self.usage]


def _response_text(response: Any) -> str:
    return "".join(block.text for block in response.content if getattr(block, "type", None) == "text")


def _validate(schema: type[BaseModel], text: str) -> tuple[Optional[BaseModel], Optional[str]]:
    try:
        return schema.model_validate(json.loads(text)), None
    except json.JSONDecodeError as exc:
        return None, f"The response was not valid JSON: {exc}"
    except ValidationError as exc:
        return None, str(exc)


def _call_structured(
    client: Any,
    *,
    model: str,
    system_text: str,
    user_content: str,
    json_schema: dict,
    schema: type[BaseModel],
    max_tokens: int,
    extra_check: Optional[Callable[[BaseModel], Optional[str]]] = None,
) -> LLMCallResult:
    system = [{"type": "text", "text": system_text, "cache_control": {"type": "ephemeral"}}]
    output_config = {"format": {"type": "json_schema", "schema": json_schema}}
    messages: list[dict] = [{"role": "user", "content": user_content}]

    def validate(text: str) -> tuple[Optional[BaseModel], Optional[str]]:
        parsed, error = _validate(schema, text)
        if parsed is not None and extra_check is not None:
            error = extra_check(parsed)
            if error is not None:
                parsed = None
        return parsed, error

    def send() -> Any:
        return client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            output_config=output_config,
            messages=messages,
        )

    start = time.monotonic()
    response = send()
    request_usages = [TokenUsage.from_api_usage(response.usage)]
    text = _response_text(response)

    no_retry = _NO_RETRY_STOP_REASONS.get(getattr(response, "stop_reason", None))
    if no_retry:
        parsed, error = None, no_retry
    else:
        parsed, error = validate(text)
        if error is not None:
            messages.append({"role": "assistant", "content": text})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"Your previous response did not match the required schema: {error}\n"
                        "Respond again with corrected JSON."
                    ),
                }
            )
            retry = send()
            request_usages.append(TokenUsage.from_api_usage(retry.usage))
            no_retry = _NO_RETRY_STOP_REASONS.get(getattr(retry, "stop_reason", None))
            parsed, error = (None, no_retry) if no_retry else validate(_response_text(retry))

    return LLMCallResult(
        model=model,
        parsed=parsed,
        usage=sum(request_usages, TokenUsage()),
        latency_seconds=time.monotonic() - start,
        validation_failed=error is not None,
        error=error,
        request_usages=request_usages,
    )


def classify_page(client: Any, page_text: str, model: str) -> LLMCallResult:
    return _call_structured(
        client,
        model=model,
        system_text=build_classify_system(),
        user_content=f"Classify this page:\n\n{page_text}",
        json_schema=CLASSIFY_SCHEMA,
        schema=ClassifyResult,
        max_tokens=CLASSIFY_MAX_TOKENS,
    )


def check_page(client: Any, page_text: str, page_type: PageType, model: str) -> LLMCallResult:
    return _call_structured(
        client,
        model=model,
        system_text=build_check_system(page_type),
        user_content=f"Check this {page_type.value} page:\n\n{page_text}",
        json_schema=CHECK_SCHEMA,
        schema=CheckResult,
        max_tokens=CHECK_MAX_TOKENS,
    )


def aeo_assess_page(client: Any, page_text: str, model: str, aeo_rules: Optional[list[dict]] = None) -> LLMCallResult:
    """Rate the page against every Claude-rated rule in rules/aeo.yaml."""
    rules = aeo_rules if aeo_rules is not None else load_aeo_rules()
    rule_ids = [rule["id"] for rule in claude_rated_aeo_rules(rules)]

    def every_rule_rated(parsed: BaseModel) -> Optional[str]:
        missing = set(rule_ids) - set(parsed.ratings)
        extra = set(parsed.ratings) - set(rule_ids)
        if missing or extra:
            return f"Ratings must cover exactly these rules. Missing: {sorted(missing)}. Unexpected: {sorted(extra)}."
        return None

    return _call_structured(
        client,
        model=model,
        system_text=build_aeo_system(rules),
        user_content=f"Rate this page:\n\n{page_text}",
        json_schema=build_aeo_schema(rule_ids),
        schema=AEOAssessment,
        max_tokens=AEO_MAX_TOKENS,
        extra_check=every_rule_rated,
    )
