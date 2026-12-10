"""Tests for model/pricing config loading. No network access."""

import pytest

from docs_quality_analyzer.config import (
    default_model,
    get_model_pricing,
    load_models_config,
    load_pricing_config,
    resolve_model,
)


def test_resolve_model_known_short_name():
    assert resolve_model("haiku") == "claude-haiku-5-5"


def test_resolve_model_unknown_name_passes_through():
    # Lets --model accept a full ID or a future alias we haven't mapped yet.
    assert resolve_model("claude-opus-5-5") == "claude-opus-5-5"
    assert resolve_model("some-future-model-id") == "some-future-model-id"


def test_default_model_resolves_to_cheapest_current_model():
    assert default_model() == "claude-haiku-5-5"


def test_models_config_has_entries_for_every_mapped_model():
    models_config = load_models_config()
    pricing_config = load_pricing_config()
    for short_name, model_id in models_config["models"].items():
        assert model_id in pricing_config, f"{short_name} -> {model_id} has no pricing entry"


def test_get_model_pricing_unknown_model_raises_clear_error():
    with pytest.raises(KeyError, match="No pricing entry"):
        get_model_pricing("not-a-real-model")


def test_haiku_has_long_context_pricing_tier():
    pricing = get_model_pricing("claude-haiku-5-5")
    assert pricing.long_context_threshold_tokens == 100_000
    assert pricing.input_per_mtok_long > pricing.input_per_mtok
