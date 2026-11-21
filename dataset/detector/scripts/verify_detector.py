"""Check that the detector source files are unchanged (same code as the Forex repository, release 2.0.0).

    python scripts/verify_detector.py

Compares SHA-256 hashes (line endings normalised, so Windows / Linux checkouts agree) with DETECTOR_SHA256.txt.
Exit code 1 if a file differs or is missing. Run it before and after every detection run you report in a paper;
if you change detector code or defaults on purpose, the datasets are no longer comparable: say so and regenerate
DETECTOR_SHA256.txt with --update.
"""

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "DETECTOR_SHA256.txt"
FILES = sorted([*(ROOT / "src/pattern_detection/patterns").glob("*.py"),
                *(ROOT / "src/pattern_detection" / f for f in ("indicators.py", "timeframe.py", "io.py", "rendering.py", "batch.py"))])


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--update" in argv:
        header = [l for l in LIST.read_text(encoding="utf-8").splitlines() if l.startswith("#")]
        LIST.write_text("\n".join(header + [f"{digest(p)}  {p.relative_to(ROOT).as_posix()}" for p in FILES]) + "\n", encoding="utf-8")
        print(f"{len(FILES)} hashes written to {LIST.name}")
        return 0
    expected = {}
    for line in LIST.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            value, name = line.split(None, 1)
            expected[name.strip()] = value
    bad = []
    for name, value in expected.items():
        path = ROOT / name
        if not path.is_file():
            bad.append(f"missing   {name}")
        elif digest(path) != value:
            bad.append(f"CHANGED   {name}")
    extra = sorted({p.relative_to(ROOT).as_posix() for p in FILES} - set(expected))
    bad += [f"not listed {name}" for name in extra]
    if bad:
        print("The detector differs from the recorded version:\n  " + "\n  ".join(bad))
        return 1
    print(f"OK: {len(expected)} detector files are identical to the recorded version")
    return 0


if __name__ == "__main__":
    sys.exit(main())
