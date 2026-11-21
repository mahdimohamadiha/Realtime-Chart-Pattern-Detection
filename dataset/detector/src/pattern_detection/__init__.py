"""Chart-pattern detection on OHLC data: V-Top, V-Bottom, Double Top, Double Bottom, Triple Top, Triple Bottom, Head & Shoulders, Inverse H&S."""

from .batch import (
    BatchResult, extract_csv_files, filter_csv_files, process_csv_file, run_batch, save_tables, zip_images,
)
from .data import DataSource, find_default_data
from .patterns import PATTERN_KEYS, PatternSpec, get_spec
from .report import build_report_tables, format_report, save_report

__version__ = "2.1.0"

__all__ = [
    "BatchResult", "DataSource", "PATTERN_KEYS", "PatternSpec", "__version__", "build_report_tables",
    "extract_csv_files", "filter_csv_files", "find_default_data", "format_report", "get_spec", "process_csv_file",
    "run_batch", "save_report", "save_tables", "zip_images",
]
