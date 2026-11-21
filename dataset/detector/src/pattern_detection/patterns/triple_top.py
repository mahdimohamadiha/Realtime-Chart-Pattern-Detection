"""Triple Top detector (bearish).

Three swing highs of roughly equal height separated by two valleys; the neckline is horizontal at the lower valley.
Confirmed by a close below the neckline. Before the first top the price must have come from BELOW the neckline
(an upward neckline break), exactly like the Double Top.

The rules live in `_triple.py` (shared with the mirror-image `triple_bottom.py`); this module only fixes the
orientation and registers the detector. Every price threshold is a multiple of the local ATR
(see `pattern_detection.indicators`).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import _triple as t
from .base import PatternSpec

__all__ = ["TripleTopConfig", "SPEC"]

O = t.TOP

PATTERN_COLUMNS = t.pattern_columns(O)


@dataclass(frozen=True)
class TripleTopConfig(t.TripleConfig):
    """Parameters of the Triple Top detector (all fields are documented in `TripleConfig`)."""


def find_candidates(swing_table, atr, config):
    """Uniform entry point used by the batch runner: (Top1, Top2, Top3) triples of swing highs."""
    return t.find_candidates(O, swing_table, atr, config.tolerance_atr, config.min_pattern_width,
                             config.max_pattern_width, config.min_side_width)


def validate_candidates(cand_table, frame, low_bar_set, config):
    """Validate + score every candidate; `low_bar_set` = bars of the swing lows (the valleys must be among them)."""
    return t.validate_candidates(O, cand_table, frame, low_bar_set, config)


def deduplicate_patterns(patterns, max_overlap):
    """Keep the best-scoring Triple Top per top / time span."""
    return t.deduplicate(O, patterns, max_overlap)


def pattern_bar_range(frame_len, pattern, pad_bars=0):
    """Bar range [start, stop) of the exported image."""
    return t.pattern_bar_range(O, frame_len, pattern, pad_bars)


SPEC = PatternSpec(
    key="triple_top",
    title="Triple Top",
    config_cls=TripleTopConfig,
    find_candidates=find_candidates,
    validate_candidates=validate_candidates,
    deduplicate=deduplicate_patterns,
    bar_range=pattern_bar_range,
    swing_kind="low",
    candidate_column="candidate_triples",
    default_export_dir="triple_top_patterns",
    default_summary_csv="triple_top_summary.csv",
    default_output_csv="triple_tops_all.csv",
)
