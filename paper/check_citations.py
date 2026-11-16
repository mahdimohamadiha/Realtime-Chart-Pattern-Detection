#!/usr/bin/env python
"""Check the reference list: every [n] exists, first appearances are 1, 2, 3, ... in order, every reference is cited,
and no private-repository reference is present."""
import importlib.util
import re
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("build_paper", Path(__file__).with_name("build_paper.py"))
bp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bp)

texts = [bp.ABSTRACT] + [p for kind, p in bp.BODY if isinstance(p, str)] + [bp.AVAIL]
order = []
for t in texts:
    for m in re.finditer(r"\[(\d+)\](?:–\[(\d+)\])?", t):
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        order.extend(range(a, b + 1))
n = len(bp.REFS)
first = []
for c in order:
    if c not in first:
        first.append(c)
ok = True
def chk(name, cond, extra=""):
    global ok
    ok &= bool(cond); print(("OK  " if cond else "FAIL"), name, extra)

chk("reference count 20-25", 20 <= n <= 25, f"({n})")
chk("all cited numbers exist", all(1 <= c <= n for c in first), f"max cited {max(first)}")
chk("first appearances ascending 1..n", first == list(range(1, len(first) + 1)), f"{first}")
chk("every reference is cited", set(first) == set(range(1, n + 1)), f"uncited {sorted(set(range(1, n + 1)) - set(first))}")
chk("no private repo references", not any("GitHub repository" in r or "Mohammadiha" in r for r in bp.REFS))
print("ALL OK" if ok else "SOME CHECKS FAILED"); sys.exit(0 if ok else 1)
