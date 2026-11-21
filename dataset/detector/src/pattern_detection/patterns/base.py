"""Common description of a pattern detector, consumed by `pattern_detection.batch`."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class PatternSpec:
    """Everything the batch runner needs to know about one pattern type.

    key                  short identifier used for the CLI and the registry (e.g. ``"double_top"``)
    title                human readable name
    config_cls           frozen dataclass with all tunable parameters of the detector
    find_candidates      ``(swing_table, atr, config) -> DataFrame`` of candidate pairs / triples
    validate_candidates  ``(candidates, frame, swing_bar_set, config) -> (patterns, rejection_counts)``
    deduplicate          ``(patterns, max_overlap) -> patterns`` (greedy by score, deterministic)
    bar_range            ``(n_bars, pattern_row, pad_bars) -> (start, stop)`` of the exported image
    swing_kind           ``"low"`` for patterns validated against swing lows (tops), ``"high"`` for bottoms
    candidate_column     name of the candidate-count column in the per-file summary
    default_*            default output names used by the CLI
    """

    key: str
    title: str
    config_cls: type
    find_candidates: Callable[..., Any]
    validate_candidates: Callable[..., Any]
    deduplicate: Callable[..., Any]
    bar_range: Callable[..., Any]
    swing_kind: str
    candidate_column: str
    default_export_dir: str
    default_summary_csv: str
    default_output_csv: str
