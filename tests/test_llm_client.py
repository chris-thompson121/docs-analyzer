"""Tests for the classify/check LLM calls: forced tool use, pydantic
validation, and the validation-retry-once policy. No network access --
every test drives llm_client against FakeAnthropicClient.
"""

from docs_quality_analyzer.llm_client import check_page, classify_page
from docs_quality_analyzer.models import CheckResult, ClassifyResult, PageType
from docs_quality_analyzer.tools import CHECK_TOOL, CLASSIFY_TOOL
from tests.fakes import FakeAnthropicClient, FakeMessage, FakeToolUseBlock, FakeUsage

VALID_CLASSIFY_INPUT = {
    "page_type": "how-to",
    "confidence": 0.9,
    "is_mixed_type": False,
    "mixed_type_sections": [],
}

INVALID_CLASSIFY_INPUT = {
    "page_type": "how-to",
    "confidence": 7.0,  # out of range -- fails pydantic's ge=0, le=1
    "is_mixed_type": False,
    "mixed_type_sections": [],
}


def _classify_response(input_dict: dict, usage: FakeUsage | None = None) -> FakeMessage:
    block = FakeToolUseBlock(name=CLASSIFY_TOOL["name"], input=input_dict)
    return FakeMessage(content=[block], usage=usage or FakeUsage())


def _check_response(input_dict: dict, usage: FakeUsage | None = None) -> FakeMessage:
    block = FakeToolUseBlock(name=CHECK_TOOL["name"], input=input_dict)
    return FakeMessage(content=[block], usage=usage or FakeUsage())


def test_classify_page_valid_response_parses_and_does_not_retry():
    client = FakeAnthropicClient([_classify_response(VALID_CLASSIFY_INPUT)])

    result = classify_page(client, "# How to do a thing\n\n1. Do it.", model="claude-haiku-5-5")

    assert isinstance(result.parsed, ClassifyResult)
    assert result.parsed.page_type == PageType.HOW_TO
    assert result.validation_failed is False
    assert len(client.messages.calls) == 1


def test_classify_page_forces_the_tool_and_caches_the_system_prompt():
    client = FakeAnthropicClient([_classify_response(VALID_CLASSIFY_INPUT)])

    classify_page(client, "some page text", model="claude-haiku-5-5")

    call = client.messages.calls[0]
    assert call["tool_choice"] == {"type": "tool", "name": "classify_page"}
    assert call["tools"] == [CLASSIFY_TOOL]
    assert call["system"][0]["cache_control"] == {"type": "ephemeral"}


def test_classify_page_retries_once_on_invalid_input_then_succeeds():
    client = FakeAnthropicClient(
        [
            _classify_response(INVALID_CLASSIFY_INPUT),
            _classify_response(VALID_CLASSIFY_INPUT),
        ]
    )

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.validation_failed is False
    assert isinstance(result.parsed, ClassifyResult)
    assert len(client.messages.calls) == 2
    # The retry call must include the original tool_use and an is_error tool_result.
    retry_messages = client.messages.calls[1]["messages"]
    assert retry_messages[-1]["content"][0]["is_error"] is True


def test_classify_page_records_failure_after_second_invalid_response_without_a_third_call():
    client = FakeAnthropicClient(
        [
            _classify_response(INVALID_CLASSIFY_INPUT),
            _classify_response(INVALID_CLASSIFY_INPUT),
        ]
    )

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.validation_failed is True
    assert result.parsed is None
    assert len(client.messages.calls) == 2  # no third attempt


def test_classify_page_sums_usage_across_the_retry():
    client = FakeAnthropicClient(
        [
            _classify_response(INVALID_CLASSIFY_INPUT, usage=FakeUsage(input_tokens=100, output_tokens=20)),
            _classify_response(VALID_CLASSIFY_INPUT, usage=FakeUsage(input_tokens=5, output_tokens=10)),
        ]
    )

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.usage.input_tokens == 105
    assert result.usage.output_tokens == 30


def test_classify_page_reports_cache_applied_from_usage():
    client = FakeAnthropicClient(
        [_classify_response(VALID_CLASSIFY_INPUT, usage=FakeUsage(cache_read_input_tokens=500))]
    )

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.usage.cache_applied is True


def test_check_page_valid_response_with_findings():
    findings_input = {
        "findings": [
            {
                "rule_id": "active-voice",
                "severity": "warning",
                "location": "Introduction",
                "excerpt": "Mistakes were made by the configuration.",
                "explanation": "This sentence uses passive voice.",
                "suggested_fix": "Rewrite as 'The configuration made mistakes' or name who made them.",
            }
        ]
    }
    client = FakeAnthropicClient([_check_response(findings_input)])

    result = check_page(client, "# A how-to page", page_type=PageType.HOW_TO, model="claude-haiku-5-5")

    assert isinstance(result.parsed, CheckResult)
    assert len(result.parsed.findings) == 1
    assert result.parsed.findings[0].rule_id == "active-voice"


def test_check_page_system_prompt_mentions_only_the_detected_type():
    client = FakeAnthropicClient([_check_response({"findings": []})])

    check_page(client, "page text", page_type=PageType.REFERENCE, model="claude-haiku-5-5")

    system_text = client.messages.calls[0]["system"][0]["text"]
    assert "### reference" in system_text
    assert "### tutorial" not in system_text
