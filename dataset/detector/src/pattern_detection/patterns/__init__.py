"""Registry of all available pattern detectors."""

from __future__ import annotations

from importlib import import_module

from .base import PatternSpec

# Same order as the class numbers of the selected dataset (1_V_Top ... 8_Inverse_Head_and_Shoulders).
PATTERN_KEYS = (
    "v_top",
    "v_bottom",
    "double_top",
    "double_bottom",
    "triple_top",
    "triple_bottom",
    "head_and_shoulders",
    "inverse_head_and_shoulders",
)


def get_spec(key: str) -> PatternSpec:
    """Return the `PatternSpec` of a pattern (imports its module lazily)."""
    if key not in PATTERN_KEYS:
        raise KeyError(f"unknown pattern '{key}'. Available: {', '.join(PATTERN_KEYS)}")
    return import_module(f"{__name__}.{key}").SPEC


__all__ = ["PATTERN_KEYS", "PatternSpec", "get_spec"]
