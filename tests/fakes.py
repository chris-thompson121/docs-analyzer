"""A minimal fake Anthropic client for tests that never touch the network.

Implements only the surface llm_client.py actually calls:
client.messages.create(...) returning an object with .content and
.usage. Canned responses are handed out once each, in order, so a test
can script "first call returns bad input, second returns good input" to
exercise the validation-retry path deterministically.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class FakeTextBlock:
    text: str
    type: str = "text"


def FakeJsonBlock(input: dict) -> FakeTextBlock:
    """A text block holding JSON, as a structured-outputs response returns it."""
    return FakeTextBlock(text=json.dumps(input))


@dataclass
class FakeUsage:
    input_tokens: int = 10
    output_tokens: int = 10
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0


@dataclass
class FakeMessage:
    content: list
    usage: FakeUsage = field(default_factory=FakeUsage)
    stop_reason: str = "end_turn"


class _FakeMessages:
    def __init__(self, responses: list[FakeMessage]):
        self._responses = list(responses)
        self.calls: list[dict] = []

    def create(self, **kwargs) -> FakeMessage:
        self.calls.append(kwargs)
        if not self._responses:
            raise AssertionError("FakeAnthropicClient: ran out of canned responses")
        return self._responses.pop(0)


class FakeAnthropicClient:
    def __init__(self, responses: list[FakeMessage]):
        self.messages = _FakeMessages(responses)


def fake_aeo_ratings(rating: str = "meets", skip: tuple[str, ...] = ()) -> dict:
    """An AEO response rating every Claude-rated rule in rules/aeo.yaml the same way."""
    from docs_quality_analyzer.rules_loader import claude_rated_aeo_rules, load_aeo_rules

    return {
        "ratings": {
            rule["id"]: {"evidence": "a quote", "explanation": "A reason.", "rating": rating}
            for rule in claude_rated_aeo_rules(load_aeo_rules())
            if rule["id"] not in skip
        }
    }
