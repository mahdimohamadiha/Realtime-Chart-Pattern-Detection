#!/usr/bin/env python
"""Run the 1D-model augmentation / regularisation sweep on Kaggle: two jobs per kernel (one per GPU), kernels one after
another. Each kernel's outputs are downloaded to runs/kaggle/sweep<i>/ ; val metrics decide (test is never touched)."""
import subprocess, sys
from pathlib import Path

AUG = "--noise 0.03 --warp-min 0.8 --warp-max 1.25"
COMMON = "--epochs 100 --eval-every 10 --workers 2"
PAIRS = [
    [("a_noise", "--noise 0.03"), ("b_warp", "--warp-min 0.8 --warp-max 1.25")],
    [("c_aug", AUG), ("d_reg", "--dropout 0.3 --wd 0.05")],
    [("e_aug_reg", AUG + " --dropout 0.3 --wd 0.05"), ("f_aug_c32", AUG + " --channels 32")],
    [("g_aug_bg4", AUG + " --bg-ratio 4"), ("h_aug_c128", AUG + " --channels 128")],
]
PREFIX = sys.argv[1] if len(sys.argv) > 1 else "sweep"
START = int(sys.argv[2]) if len(sys.argv) > 2 else 0
root = Path(__file__).resolve().parent
for i, pair in enumerate(PAIRS):
    if i < START:
        continue
    cmd = [sys.executable, str(root / "kaggle_launch.py"), "--name", f"{PREFIX}{i}", "--slug", f"{PREFIX}{i}"]
    if i > START:
        cmd.append("--no-upload")
    for name, extra in pair:
        cmd += ["--job", f"--name {name} {COMMON} {extra}"]
    print("LAUNCH", i, [n for n, _ in pair], flush=True)
    r = subprocess.run(cmd)
    print("DONE", i, "exit", r.returncode, flush=True)
