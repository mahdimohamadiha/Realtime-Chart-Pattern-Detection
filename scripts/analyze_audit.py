#!/usr/bin/env python
"""Acceptance rate per group of the blind audit (with Wilson 95% interval).  python scripts/analyze_audit.py decisions_audit_audit.csv"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - w) / d, (c + w) / d


def main():
    key = pd.read_csv(Path("reports/diagnosis/audit_key.csv"))
    dec = pd.concat([pd.read_csv(f) for f in sys.argv[1:]]).drop_duplicates("id", keep="last")
    m = dec.merge(key, on="id")
    rows = []
    for g in ["tp", "ignored", "isolated", "low_isolated"]:
        x = m[m.group == g]; k = int((x.decision == "accept").sum()); lo, hi = wilson(k, len(x))
        rows.append({"group": g, "judged": len(x), "accepted": k, "rate": round(k / max(len(x), 1), 3), "ci95": f"[{lo:.2f}, {hi:.2f}]"})
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
