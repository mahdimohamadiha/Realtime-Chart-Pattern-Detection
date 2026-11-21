"""V-Bottom detector (bullish spike reversal).

A sharp, nearly straight fall from a left base (swing high) into ONE trough, followed by an equally sharp rise back to
the level of the base. Confirmed by a close above the neckline (a horizontal line at the left-base level).

This is the exact mirror image of the V-Top: the rules live in `_vshape.py` and are applied to negated prices.
Every price threshold is a multiple of the local ATR (see `pattern_detection.indicators`).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import _vshape as v
from .base import PatternSpec

__all__ = ["VBottomConfig", "SPEC"]

O = v.BOTTOM

PATTERN_COLUMNS = v.pattern_columns(O)


@dataclass(frozen=True)
class VBottomConfig(v.VShapeConfig):
    """Parameters of the V-Bottom detector (all fields are documented in `VShapeConfig`)."""


def find_candidates(swing_table, atr, config):
    """Uniform entry point used by the batch runner: (left swing high, trough) pairs."""
    return v.find_candidates(O, swing_table, atr, config.min_pattern_width, config.max_pattern_width)


def validate_candidates(cand_table, frame, high_bar_set, config):
    """Validate + score every candidate. `high_bar_set` is part of the common signature and not needed here."""
    return v.validate_candidates(O, cand_table, frame, config)


def deduplicate_patterns(patterns, max_overlap):
    """Keep the best-scoring V-Bottom per trough / left base / time span."""
    return v.deduplicate(O, patterns, max_overlap)


pattern_bar_range = v.pattern_bar_range


SPEC = PatternSpec(
    key="v_bottom",
    title="V-Bottom",
    config_cls=VBottomConfig,
    find_candidates=find_candidates,
    validate_candidates=validate_candidates,
    deduplicate=deduplicate_patterns,
    bar_range=pattern_bar_range,
    swing_kind="high",
    candidate_column="candidate_pairs",
    default_export_dir="v_bottom_patterns",
    default_summary_csv="v_bottom_summary.csv",
    default_output_csv="v_bottoms_all.csv",
)
