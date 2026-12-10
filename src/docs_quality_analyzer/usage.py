"""Token usage, decoupled from the Anthropic SDK's own usage object.

docscheck only ever needs four numbers out of a response's `usage`:
input, output, cache-write, and cache-read tokens. Defining a small
struct for exactly those -- rather than passing the SDK's Usage object
around -- means cost.py and report.py don't depend on the SDK's response
shape, and tests can construct usage values without building a fake SDK
object that matches its exact field set.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0

    def __add__(self, other: "TokenUsage") -> "TokenUsage":
        return TokenUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cache_creation_input_tokens=(
                self.cache_creation_input_tokens + other.cache_creation_input_tokens
            ),
            cache_read_input_tokens=(
                self.cache_read_input_tokens + other.cache_read_input_tokens
            ),
        )

    @property
    def cache_applied(self) -> bool:
        """True if this call wrote to or read from the prompt cache at all."""
        return self.cache_creation_input_tokens > 0 or self.cache_read_input_tokens > 0

    @property
    def total_input_tokens(self) -> int:
        """Total input size, including cached tokens -- see prompt caching docs.

        `input_tokens` alone only counts tokens after the last cache
        breakpoint, so it understates total input whenever caching hits.
        """
        return self.input_tokens + self.cache_creation_input_tokens + self.cache_read_input_tokens

    @classmethod
    def from_api_usage(cls, api_usage: Any) -> "TokenUsage":
        return cls(
            input_tokens=getattr(api_usage, "input_tokens", None) or 0,
            output_tokens=getattr(api_usage, "output_tokens", None) or 0,
            cache_creation_input_tokens=getattr(api_usage, "cache_creation_input_tokens", None) or 0,
            cache_read_input_tokens=getattr(api_usage, "cache_read_input_tokens", None) or 0,
        )
