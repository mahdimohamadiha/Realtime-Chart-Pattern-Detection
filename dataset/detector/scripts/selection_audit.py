"""Selection audit of the hand-picked dataset (run from the project root).

Reads   output/<pattern>_all.csv, output/<pattern>_summary.csv, selected_dataset/<pattern>_selected_300.csv
Writes  reports/selection_audit.csv        one row per class (examined / detected / kept / score / AUCs)
        reports/selection_audit_rules.csv  rejection reasons of the detector (summed over files)
        reports/selection_audit.md         the same tables in Markdown

Everything is computed from files that already exist; nothing is re-detected.
Not kept = detected but not in the final 300. The manual review outcome per candidate is not stored, so "not kept"
mixes manual rejections with suitable candidates left out by the cap of 300 per class (the scarcest class fixed the size,
in the other classes the best 300 were chosen); it is not a rejection rate.
"""
import collections
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

ROOT = Path(__file__).resolve().parents[1]
OUT, SEL, REP = ROOT / "output", ROOT / "selected_dataset", ROOT / "reports"

# key, abbreviation, all-file, selected-file, summary-file, smoothness columns, similarity column
CLASSES = [
    ("v_top", "ST", "v_tops_all.csv", "v_top_selected_300.csv", "v_top_summary.csv", ["up_efficiency", "down_efficiency"], None),
    ("v_bottom", "IST", "v_bottoms_all.csv", "v_bottom_selected_300.csv", "v_bottom_summary.csv", ["up_efficiency", "down_efficiency"], None),
    ("double_top", "DT", "double_tops_all.csv", "double_top_selected_300.csv", "double_top_summary.csv", ["leg_efficiency"], "top_similarity"),
    ("double_bottom", "IDT", "double_bottoms_all.csv", "double_bottom_selected_300.csv", "double_bottom_summary.csv", ["leg_efficiency"], "bottom_similarity"),
    ("triple_top", "TT", "triple_tops_all.csv", "triple_top_selected_300.csv", "triple_top_summary.csv", ["leg_efficiency"], "top_similarity"),
    ("triple_bottom", "ITT", "triple_bottoms_all.csv", "triple_bottom_selected_300.csv", "triple_bottom_summary.csv", ["leg_efficiency"], "bottom_similarity"),
    ("head_shoulders", "HAS", "head_shoulders_all.csv", "head_shoulders_selected_300.csv", "head_shoulders_summary.csv", ["flank_efficiency"], "shoulder_similarity"),
    ("inverse_head_shoulders", "IHAS", "inverse_head_shoulders_all.csv", "inverse_head_shoulders_selected_300.csv", "inverse_head_shoulders_summary.csv", ["flank_efficiency"], "shoulder_similarity"),
]


def auc(kept, other):
    """P(value of a kept pattern > value of a not-kept pattern); 0.5 = no relation."""
    u = mannwhitneyu(kept, other, alternative="two-sided").statistic
    return u / (len(kept) * len(other))


def md_table(df):
    """Markdown table without extra dependencies (pandas.to_markdown needs `tabulate`)."""
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in row) + " |")
    return "\n".join(lines)


def main():
    REP.mkdir(exist_ok=True)
    rows, rule_rows = [], []
    for key, ab, f_all, f_sel, f_sum, smooth, sim in CLASSES:
        d = pd.read_csv(OUT / f_all)
        sel = pd.read_csv(SEL / f_sel)
        d["kept"] = d["image_number"].isin(set(sel["image_number"])).astype(int)
        assert d["kept"].sum() == len(sel), f"{key}: selected rows not found in the detections"
        k, n = d[d.kept == 1], d[d.kept == 0]
        q1, q3 = d["score"].quantile([0.25, 0.75])
        su = pd.read_csv(OUT / f_sum)
        cand_col = [c for c in su.columns if c.startswith("candidate")][0]
        d["smooth"] = d[smooth].mean(axis=1)
        k, n = d[d.kept == 1], d[d.kept == 0]
        rows.append(dict(
            cls=ab, examined=int(su[cand_col].sum()), detected=len(d), kept=len(k), not_kept=len(n),
            kept_pct=100 * len(k) / len(d),
            score_median_all=d.score.median(), score_median_kept=k.score.median(),
            kept_rate_q1=100 * (k.score <= q1).sum() / (d.score <= q1).sum(),
            kept_rate_q4=100 * (k.score > q3).sum() / (d.score > q3).sum(),
            kept_share_in_q1=100 * (k.score <= q1).mean(), kept_share_in_q4=100 * (k.score > q3).mean(),
            auc_score=auc(k.score, n.score), auc_smoothness=auc(k.smooth.dropna(), n.smooth.dropna()),
            auc_similarity=auc(k[sim], n[sim]) if sim else np.nan))
        cnt = collections.Counter()
        for t in su["top_rejections"].dropna():          # "reason:count, reason:count, ..." (top 3 per file)
            for part in str(t).split(","):
                if ":" in part:
                    r, c = part.rsplit(":", 1)
                    cnt[r.strip()] += int(c)
        for r, c in cnt.most_common():
            rule_rows.append(dict(cls=ab, reason=r, count=c, share_of_examined_pct=100 * c / int(su[cand_col].sum())))
    R = pd.DataFrame(rows)
    rules = pd.DataFrame(rule_rows)
    R.round(3).to_csv(REP / "selection_audit.csv", index=False)
    rules.round(3).to_csv(REP / "selection_audit_rules.csv", index=False)
    with open(REP / "selection_audit.md", "w", encoding="utf-8") as f:
        f.write("# Selection audit\n\nNot kept = detected but not in the final 300 (manual rejections and suitable candidates left out by the cap of 300 per class are not separable; not a rejection rate).\n\n")
        f.write(md_table(R.round(2)) + "\n\n## Rejection reasons of the detector (three most frequent per file, summed)\n\n")
        f.write(md_table(rules.round(2)) + "\n")
    print(R.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
