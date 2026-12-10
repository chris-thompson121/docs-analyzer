"""Calls Claude to classify a page's Diataxis type and check it against rules.

Both steps force a specific tool via tool_choice, so the response is
always one structured call rather than prose Claude might phrase
differently each time -- see tools.py for the schemas. A forced tool
call guarantees the response is *shaped* like the schema; it doesn't
guarantee the values make sense (a confidence of 7, an empty rule_id).
Pydantic validation is the second line of defense for that, independent
of the first.

On a validation failure, the error is fed back to Claude as an
`is_error` tool_result and the call is retried exactly once -- per
project policy, docscheck never silently loops on a bad response. A
second failure is recorded on the result (validation_failed=True) rather
than raised, so one bad page doesn't stop a batch run.

The shared instructions + rules go in the system prompt behind a single
cache_control breakpoint. Across a batch run, every call for the same
step (classify or check) sends the identical tools list and system text,
varying only the page text in the user message -- that's what makes the
cache hit from the second page onward. Classify and check don't share a
cache entry with each other, since they use different tools.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Optional

from pydantic import BaseModel, ValidationError

from docs_quality_analyzer.models import CheckResult, ClassifyResult, PageType
from docs_quality_analyzer.prompts import build_check_system, build_classify_system
from docs_quality_analyzer.tools import CHECK_TOOL, CLASSIFY_TOOL
from docs_quality_analyzer.usage import TokenUsage

CLASSIFY_MAX_TOKENS = 1024
CHECK_MAX_TOKENS = 8192


@dataclass
class LLMCallResult:
    model: str
    parsed: Optional[BaseModel]
    usage: TokenUsage
    latency_seconds: float
    validation_failed: bool


def _find_tool_use(response: Any, tool_name: str) -> Any:
    for block in response.content:
        if getattr(block, "type", None) == "tool_use" and block.name == tool_name:
            return block
    return None


def _validate(schema: type[BaseModel], raw_input: Optional[dict]) -> tuple[Optional[BaseModel], Optional[str]]:
    if raw_input is None:
        return None, "The model did not call the required tool."
    try:
        return schema.model_validate(raw_input), None
    except ValidationError as exc:
        return None, str(exc)


def _call_with_forced_tool(
    client: Any,
    *,
    model: str,
    system_text: str,
    user_content: str,
    tool: dict,
    schema: type[BaseModel],
    max_tokens: int,
) -> LLMCallResult:
    system = [{"type": "text", "text": system_text, "cache_control": {"type": "ephemeral"}}]
    tool_choice = {"type": "tool", "name": tool["name"]}
    messages: list[dict] = [{"role": "user", "content": user_content}]

    start = time.monotonic()
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system,
        tools=[tool],
        tool_choice=tool_choice,
        messages=messages,
    )
    usage = TokenUsage.from_api_usage(response.usage)
    tool_use = _find_tool_use(response, tool["name"])
    parsed, error = _validate(schema, tool_use.input if tool_use else None)

    if error is not None:
        messages.append({"role": "assistant", "content": response.content})
        messages.append(
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use.id if tool_use else "missing_tool_use",
                        "content": (
                            f"Your previous response did not match the required "
                            f"schema: {error}. Call {tool['name']} again with "
                            "corrected input."
                        ),
                        "is_error": True,
                    }
                ],
            }
        )
        retry_response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            tools=[tool],
            tool_choice=tool_choice,
            messages=messages,
        )
        usage = usage + TokenUsage.from_api_usage(retry_response.usage)
        retry_tool_use = _find_tool_use(retry_response, tool["name"])
        parsed, error = _validate(schema, retry_tool_use.input if retry_tool_use else None)

    latency = time.monotonic() - start
    return LLMCallResult(
        model=model,
        parsed=parsed,
        usage=usage,
        latency_seconds=latency,
        validation_failed=error is not None,
    )


def classify_page(client: Any, page_text: str, model: str) -> LLMCallResult:
    return _call_with_forced_tool(
        client,
        model=model,
        system_text=build_classify_system(),
        user_content=f"Classify this page:\n\n{page_text}",
        tool=CLASSIFY_TOOL,
        schema=ClassifyResult,
        max_tokens=CLASSIFY_MAX_TOKENS,
    )


def check_page(client: Any, page_text: str, page_type: PageType, model: str) -> LLMCallResult:
    return _call_with_forced_tool(
        client,
        model=model,
        system_text=build_check_system(page_type),
        user_content=f"Check this {page_type.value} page:\n\n{page_text}",
        tool=CHECK_TOOL,
        schema=CheckResult,
        max_tokens=CHECK_MAX_TOKENS,
    )
