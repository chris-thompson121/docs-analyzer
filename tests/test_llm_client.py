"""Tests for the classify/check LLM calls: structured outputs, pydantic
validation, and the validation-retry-once policy. No network access --
every test drives llm_client against FakeAnthropicClient.
"""

from docs_quality_analyzer.llm_client import check_page, classify_page
from docs_quality_analyzer.models import CheckResult, ClassifyResult, PageType, Severity
from docs_quality_analyzer.schemas import CLASSIFY_SCHEMA
from tests.fakes import FakeAnthropicClient, FakeJsonBlock, FakeMessage, FakeTextBlock, FakeUsage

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


def _response(data: dict, usage: FakeUsage | None = None, stop_reason: str = "end_turn") -> FakeMessage:
    return FakeMessage(content=[FakeJsonBlock(data)], usage=usage or FakeUsage(), stop_reason=stop_reason)


def test_classify_page_valid_response_parses_and_does_not_retry():
    client = FakeAnthropicClient([_response(VALID_CLASSIFY_INPUT)])

    result = classify_page(client, "# How to do a thing\n\n1. Do it.", model="claude-haiku-5-5")

    assert isinstance(result.parsed, ClassifyResult)
    assert result.parsed.page_type == PageType.HOW_TO
    assert result.validation_failed is False
    assert len(client.messages.calls) == 1


def test_classify_page_sends_schema_as_structured_output_and_caches_the_system_prompt():
    client = FakeAnthropicClient([_response(VALID_CLASSIFY_INPUT)])

    classify_page(client, "some page text", model="claude-sonnet-5-5")

    call = client.messages.calls[0]
    assert call["output_config"] == {"format": {"type": "json_schema", "schema": CLASSIFY_SCHEMA}}
    # Sonnet 5.5 and Opus 5.5 reject forced tool use, so no tool_choice may be sent.
    assert "tool_choice" not in call and "tools" not in call
    assert call["system"][0]["cache_control"] == {"type": "ephemeral"}


def test_schemas_avoid_keywords_structured_outputs_reject():
    text = repr(CLASSIFY_SCHEMA)
    for keyword in ("minimum", "maximum", "minLength", "maxLength", "oneOf"):
        assert f"'{keyword}'" not in text


def test_classify_page_retries_once_on_invalid_input_then_succeeds():
    client = FakeAnthropicClient([_response(INVALID_CLASSIFY_INPUT), _response(VALID_CLASSIFY_INPUT)])

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.validation_failed is False
    assert isinstance(result.parsed, ClassifyResult)
    assert len(client.messages.calls) == 2
    # The retry repeats the bad answer and then the validation error.
    retry_messages = client.messages.calls[1]["messages"]
    assert retry_messages[-2]["role"] == "assistant"
    assert "did not match the required schema" in retry_messages[-1]["content"]


def test_classify_page_retries_on_text_that_is_not_json():
    client = FakeAnthropicClient(
        [FakeMessage(content=[FakeTextBlock("not json")]), _response(VALID_CLASSIFY_INPUT)]
    )

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.validation_failed is False
    assert len(client.messages.calls) == 2


def test_classify_page_records_failure_after_second_invalid_response_without_a_third_call():
    client = FakeAnthropicClient([_response(INVALID_CLASSIFY_INPUT), _response(INVALID_CLASSIFY_INPUT)])

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.validation_failed is True
    assert result.parsed is None
    assert result.error
    assert len(client.messages.calls) == 2  # no third attempt


def test_refusal_and_max_tokens_are_recorded_without_a_retry():
    for stop_reason in ("refusal", "max_tokens"):
        client = FakeAnthropicClient([_response(VALID_CLASSIFY_INPUT, stop_reason=stop_reason)])

        result = classify_page(client, "some page text", model="claude-haiku-5-5")

        assert result.validation_failed is True
        assert stop_reason in result.error
        assert len(client.messages.calls) == 1


def test_enum_values_are_accepted_in_any_capitalization():
    data = dict(VALID_CLASSIFY_INPUT, page_type="How-To", is_mixed_type=True,
                mixed_type_sections=[{"heading": "Why", "belongs_to_type": "Explanation"}])
    client = FakeAnthropicClient([_response(data)])

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.parsed.page_type == PageType.HOW_TO
    assert result.parsed.mixed_type_sections[0].belongs_to_type == PageType.EXPLANATION


def test_classify_page_sums_usage_across_the_retry():
    client = FakeAnthropicClient(
        [
            _response(INVALID_CLASSIFY_INPUT, usage=FakeUsage(input_tokens=100, output_tokens=20)),
            _response(VALID_CLASSIFY_INPUT, usage=FakeUsage(input_tokens=5, output_tokens=10)),
        ]
    )

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.usage.input_tokens == 105
    assert result.usage.output_tokens == 30
    # Kept per request too, so each request is priced on its own size.
    assert [u.input_tokens for u in result.request_usages] == [100, 5]


def test_classify_page_reports_cache_applied_from_usage():
    client = FakeAnthropicClient([_response(VALID_CLASSIFY_INPUT, usage=FakeUsage(cache_read_input_tokens=500))])

    result = classify_page(client, "some page text", model="claude-haiku-5-5")

    assert result.usage.cache_applied is True


def test_check_page_valid_response_with_findings():
    findings_input = {
        "findings": [
            {
                "rule_id": "active-voice",
                "severity": "Warning",
                "location": "Introduction",
                "excerpt": "Mistakes were made by the configuration.",
                "explanation": "This sentence uses passive voice.",
                "suggested_fix": "Rewrite as 'The configuration made mistakes' or name who made them.",
            }
        ]
    }
    client = FakeAnthropicClient([_response(findings_input)])

    result = check_page(client, "# A how-to page", page_type=PageType.HOW_TO, model="claude-haiku-5-5")

    assert isinstance(result.parsed, CheckResult)
    assert len(result.parsed.findings) == 1
    assert result.parsed.findings[0].rule_id == "active-voice"
    assert result.parsed.findings[0].severity == Severity.WARNING


def test_check_page_system_prompt_mentions_only_the_detected_type():
    client = FakeAnthropicClient([_response({"findings": []})])

    check_page(client, "page text", page_type=PageType.REFERENCE, model="claude-haiku-5-5")

    system_text = client.messages.calls[0]["system"][0]["text"]
    assert "### reference" in system_text
    assert "### tutorial" not in system_text
