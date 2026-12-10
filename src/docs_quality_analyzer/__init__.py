"""Docs Quality Analyzer: checks Markdown documentation against Diataxis and a style guide.

Package layout mirrors the pipeline: deterministic checks run first (no
API calls), then the Claude API classifies and evaluates each page. See
docs/ARCHITECTURE.md for how the modules fit together.
"""

__version__ = "0.1.0"
