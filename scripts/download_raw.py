#!/usr/bin/env python
"""Download the raw OHLC CSVs of the five markets from Hugging Face into data/raw/<DatasetName>/.

The token is read from HF_TOKEN / HUGGINGFACE_HUB_TOKEN (never stored). Existing files are skipped.
    python scripts/download_raw.py [--markets forex crypto ...] [--out data/raw]
"""
import argparse, json, os, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.constants import HF_USER, MARKETS  # noqa: E402


def _req(url):
    r = urllib.request.Request(url)
    tok = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN")
    if tok:
        r.add_header("Authorization", f"Bearer {tok}")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--markets", nargs="+", default=list(MARKETS), choices=list(MARKETS))
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--revision", default="main", help="branch / commit to pin (record it in the README)")
    a = ap.parse_args()
    for m in a.markets:
        repo = f"{HF_USER}/{MARKETS[m]}"
        with urllib.request.urlopen(_req(f"https://huggingface.co/api/datasets/{repo}/tree/{a.revision}")) as f:
            files = [e["path"] for e in json.load(f) if e["path"].endswith(".csv")]
        dest = Path(a.out) / MARKETS[m]; dest.mkdir(parents=True, exist_ok=True)
        for name in files:
            target = dest / name
            if target.is_file() and target.stat().st_size > 0:
                continue
            url = f"https://huggingface.co/datasets/{repo}/resolve/{a.revision}/{name}"
            with urllib.request.urlopen(_req(url)) as r, open(target, "wb") as w:
                w.write(r.read())
            print("downloaded", target)
        print(f"{m}: {len(files)} files in {dest}")


if __name__ == "__main__":
    main()
