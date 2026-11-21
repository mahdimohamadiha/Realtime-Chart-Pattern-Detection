"""Locating the input data automatically.

If the user does not pass ``--zip`` / ``--csv-dir``, the dataset is looked up in the repository:

1. ``data/Financial_Time_Series_Crypto_CSV/``      (already extracted folder with CSV files)
2. ``data/Financial_Time_Series_Crypto_CSV.zip``   (the archive that is committed to the repository)
3. any single ZIP archive, or any CSV files, directly inside ``data/``

``data/`` is searched next to the current working directory and next to the repository root, so the
tool works no matter where it is started from.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

__all__ = ["DEFAULT_DATASET", "DataSource", "project_root", "find_default_data", "list_csv_files"]

DEFAULT_DATASET = "Financial_Time_Series_Crypto_CSV"


@dataclass(frozen=True)
class DataSource:
    """Where the CSV files come from: a ZIP archive (``kind == 'zip'``) or a folder (``kind == 'dir'``)."""

    kind: str
    path: Path

    def __str__(self) -> str:
        return f"{self.path} ({'ZIP archive' if self.kind == 'zip' else 'folder'})"


def project_root() -> Path | None:
    """Repository root (the folder with ``pyproject.toml`` and ``src/pattern_detection``), if it can be found."""
    for start in (Path.cwd().resolve(), Path(__file__).resolve()):
        for parent in (start, *start.parents):
            if (parent / "pyproject.toml").is_file() and (parent / "src" / "pattern_detection").is_dir():
                return parent
    return None


def list_csv_files(folder) -> list[Path]:
    """All CSV files below `folder` (any depth, sorted); macOS metadata and hidden files are ignored."""
    return sorted(
        p
        for p in Path(folder).expanduser().rglob("*.csv")
        if p.is_file() and "__MACOSX" not in p.parts and not p.name.startswith(".")
    )


def _unique(paths):
    seen, out = set(), []
    for p in paths:
        key = Path(p).resolve()
        if key not in seen:
            seen.add(key)
            out.append(key)
    return out


def find_default_data(search_roots=None, dataset: str = DEFAULT_DATASET) -> DataSource:
    """Find the default dataset. `search_roots` (default: cwd and repository root) each contain a ``data/`` folder."""
    if search_roots is None:
        search_roots = [Path.cwd(), *([project_root()] if project_root() else [])]
    roots = _unique(search_roots)
    data_dirs = [r / "data" for r in roots if (r / "data").is_dir()]

    # 1) + 2) the dataset by its well-known name: extracted folder first (no extraction needed), then ZIP
    for folder in data_dirs + roots:
        candidate = folder / dataset
        if candidate.is_dir() and list_csv_files(candidate):
            return DataSource("dir", candidate)
        if (folder / f"{dataset}.zip").is_file():
            return DataSource("zip", folder / f"{dataset}.zip")

    # 3) generic fallback inside data/: exactly one ZIP, or CSV files lying around
    for folder in data_dirs:
        zips = sorted(folder.glob("*.zip"))
        if len(zips) == 1:
            return DataSource("zip", zips[0])
        if len(zips) > 1:
            names = ", ".join(z.name for z in zips)
            raise FileNotFoundError(
                f"Several ZIP archives in '{folder}' ({names}) and none is called '{dataset}.zip'. "
                "Pick one with --zip."
            )
        if list_csv_files(folder):
            return DataSource("dir", folder)

    searched = "\n  ".join(str(d / f"{dataset}[.zip]") for d in (data_dirs or [r / "data" for r in roots]))
    raise FileNotFoundError(
        "No input data found. Put the dataset at one of these locations:\n  "
        f"{searched}\nor pass --zip <archive> / --csv-dir <folder>."
    )
