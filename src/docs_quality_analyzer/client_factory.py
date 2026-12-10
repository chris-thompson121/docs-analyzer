"""Constructs the real Anthropic client. Never imported by tests.

Isolated in its own function so cli.py doesn't need to import `anthropic`
directly, and so CLI tests can monkeypatch build_client() instead of
mocking the SDK itself. The SDK's default retry behavior (exponential
backoff on 429/5xx/connection errors, max_retries=2) is left as-is --
the project's error-handling requirement explicitly allows this.
"""

from __future__ import annotations

import anthropic

from docs_quality_analyzer.config import get_api_key


def build_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=get_api_key())
