"""CenterNet focal loss (with ignore mask) + masked L1 for width / offset."""
from __future__ import annotations

import torch
import torch.nn.functional as F


def focal_loss(logits, target, mask, alpha: float = 2.0, beta: float = 4.0):
    """logits/target/mask: [B,C,W]; target is a gaussian heatmap with 1.0 at centres; mask=0 -> ignored."""
    p = torch.sigmoid(logits).clamp(1e-4, 1 - 1e-4)
    pos = (target == 1.0).float()
    pos_loss = -((1 - p) ** alpha) * torch.log(p) * pos
    neg_loss = -((1 - target) ** beta) * (p ** alpha) * torch.log(1 - p) * (1 - pos)
    n_pos = pos.sum().clamp(min=1.0)
    return ((pos_loss + neg_loss) * mask).sum() / n_pos


def detection_loss(out, batch, w_size: float = 1.0, w_off: float = 1.0):
    hm, logw, off = out
    l_hm = focal_loss(hm, batch["heatmap"], batch["hm_mask"])
    m = batch["reg_mask"]; n = m.sum().clamp(min=1.0)
    l_w = (F.l1_loss(logw, batch["logw"], reduction="none") * m).sum() / n
    l_o = (F.l1_loss(off, batch["offset"], reduction="none") * m).sum() / n
    total = l_hm + w_size * l_w + w_off * l_o           # width is regressed in log units
    return total, {"hm": float(l_hm), "w": float(l_w), "off": float(l_o)}
