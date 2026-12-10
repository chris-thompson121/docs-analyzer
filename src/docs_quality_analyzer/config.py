"""Configuration loading: API key, model names, and pricing.

Centralizing this here means the rest of the codebase never hardcodes a
model ID or a dollar figure -- both come from version-controlled YAML
(config/models.yaml, config/pricing.yaml), so updating a price or adding
a model is a config change, not a code change.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"

_dotenv_loaded = False


def _ensure_dotenv_loaded() -> None:
    global _dotenv_loaded
    if not _dotenv_loaded:
        load_dotenv(PROJECT_ROOT / ".env")
        _dotenv_loaded = True


def get_api_key() -> str:
    """Return ANTHROPIC_API_KEY, loading a local .env file if present.

    Exits with a plain-language message instead of raising a traceback:
    a missing key is a setup problem for the person running the CLI, not
    a bug, so they shouldn't have to read a stack trace to fix it.
    """
    _ensure_dotenv_loaded()
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        sys.exit(
            "Docs Quality Analyzer needs an Anthropic API key.\n"
            "Set the ANTHROPIC_API_KEY environment variable, or copy "
            ".env.example to .env and fill it in:\n"
            "  ANTHROPIC_API_KEY=sk-ant-...\n"
            "Get a key at https://platform.claude.com"
        )
    return key


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_models_config(path: Optional[Path] = None) -> dict:
    return _load_yaml(path or CONFIG_DIR / "models.yaml")


def resolve_model(name: str, models_config: Optional[dict] = None) -> str:
    """Map a short name like "haiku" to its full model ID.

    A name that isn't in the mapping is assumed to already be a full
    model ID (or an alias Anthropic recognizes) and is passed through
    unchanged. This lets --model accept either form without an allow-list
    that would need a code change every time a model ships.
    """
    config = models_config or load_models_config()
    return config["models"].get(name, name)


def default_model(models_config: Optional[dict] = None) -> str:
    config = models_config or load_models_config()
    return resolve_model(config["default"], config)


@dataclass(frozen=True)
class ModelPricing:
    input_per_mtok: float
    output_per_mtok: float
    cache_read_per_mtok: float
    cache_write_5m_multiplier: float
    cache_write_1h_multiplier: float
    long_context_threshold_tokens: Optional[int] = None
    input_per_mtok_long: Optional[float] = None
    output_per_mtok_long: Optional[float] = None
    cache_read_per_mtok_long: Optional[float] = None


def load_pricing_config(path: Optional[Path] = None) -> dict[str, ModelPricing]:
    raw = _load_yaml(path or CONFIG_DIR / "pricing.yaml")
    return {model_id: ModelPricing(**fields) for model_id, fields in raw["models"].items()}


def get_model_pricing(
    model_id: str, pricing_config: Optional[dict[str, ModelPricing]] = None
) -> ModelPricing:
    config = pricing_config or load_pricing_config()
    try:
        return config[model_id]
    except KeyError:
        raise KeyError(
            f"No pricing entry for model '{model_id}' in config/pricing.yaml. "
            "Add one before estimating or reporting cost for this model."
        ) from None
