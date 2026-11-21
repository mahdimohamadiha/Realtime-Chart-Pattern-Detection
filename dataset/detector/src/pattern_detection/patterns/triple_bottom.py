"""Triple Bottom detector (bullish).

Three swing lows of roughly equal depth separated by two peaks; the neckline is horizontal at the higher peak.
Confirmed by a close above the neckline. Before the first bottom the price must have come from ABOVE the neckline
(a downward neckline break), exactly like the Double Bottom.

This is the exact mirror image of the Triple Top: the rules live in `_triple.py` and are applied to negated prices.
Every price threshold is a multiple of the local ATR (see `pattern_detection.indicators`).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import _triple as t
from .base import PatternSpec

__all__ = ["TripleBottomConfig", "SPEC"]

O = t.BOTTOM

PATTERN_COLUMNS = t.pattern_columns(O)


@dataclass(frozen=True)
class TripleBottomConfig(t.TripleConfig):
    """Parameters of the Triple Bottom detector (all fields are documented in `TripleConfig`)."""


def find_candidates(swing_table, atr, config):
    """Uniform entry point used by the batch runner: (Bottom1, Bottom2, Bottom3) triples of swing lows."""
    return t.find_candidates(O, swing_table, atr, config.tolerance_atr, config.min_pattern_width,
                             config.max_pattern_width, config.min_side_width)


def validate_candidates(cand_table, frame, high_bar_set, config):
    """Validate + score every candidate; `high_bar_set` = bars of the swing highs (the peaks must be among them)."""
    return t.validate_candidates(O, cand_table, frame, high_bar_set, config)


def deduplicate_patterns(patterns, max_overlap):
    """Keep the best-scoring Triple Bottom per bottom / time span."""
    return t.deduplicate(O, patterns, max_overlap)


def pattern_bar_range(frame_len, pattern, pad_bars=0):
    """Bar range [start, stop) of the exported image."""
    return t.pattern_bar_range(O, frame_len, pattern, pad_bars)


SPEC = PatternSpec(
    key="triple_bottom",
    title="Triple Bottom",
    config_cls=TripleBottomConfig,
    find_candidates=find_candidates,
    validate_candidates=validate_candidates,
    deduplicate=deduplicate_patterns,
    bar_range=pattern_bar_range,
    swing_kind="high",
    candidate_column="candidate_triples",
    default_export_dir="triple_bottom_patterns",
    default_summary_csv="triple_bottom_summary.csv",
    default_output_csv="triple_bottoms_all.csv",
)
