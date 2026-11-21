"""V-Top detector (bearish spike reversal).

A sharp, nearly straight rise from a left base (swing low) into ONE peak, followed by an equally sharp fall back to
the level of the base. Confirmed by a close below the neckline (a horizontal line at the left-base level).

The rules live in `_vshape.py` (shared with the mirror-image `v_bottom.py`); this module only fixes the orientation and
registers the detector. Every price threshold is a multiple of the local ATR (see `pattern_detection.indicators`).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import _vshape as v
from .base import PatternSpec

__all__ = ["VTopConfig", "SPEC"]

O = v.TOP

PATTERN_COLUMNS = v.pattern_columns(O)


@dataclass(frozen=True)
class VTopConfig(v.VShapeConfig):
    """Parameters of the V-Top detector (all fields are documented in `VShapeConfig`)."""


def find_candidates(swing_table, atr, config):
    """Uniform entry point used by the batch runner: (left swing low, peak) pairs."""
    return v.find_candidates(O, swing_table, atr, config.min_pattern_width, config.max_pattern_width)


def validate_candidates(cand_table, frame, low_bar_set, config):
    """Validate + score every candidate. `low_bar_set` is part of the common signature and not needed here."""
    return v.validate_candidates(O, cand_table, frame, config)


def deduplicate_patterns(patterns, max_overlap):
    """Keep the best-scoring V-Top per peak / left base / time span."""
    return v.deduplicate(O, patterns, max_overlap)


pattern_bar_range = v.pattern_bar_range


SPEC = PatternSpec(
    key="v_top",
    title="V-Top",
    config_cls=VTopConfig,
    find_candidates=find_candidates,
    validate_candidates=validate_candidates,
    deduplicate=deduplicate_patterns,
    bar_range=pattern_bar_range,
    swing_kind="low",
    candidate_column="candidate_pairs",
    default_export_dir="v_top_patterns",
    default_summary_csv="v_top_summary.csv",
    default_output_csv="v_tops_all.csv",
)
