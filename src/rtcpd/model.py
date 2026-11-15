"""1D fully-convolutional detector (CenterNet-1D): stride-1 output, so every bar gets class scores + box."""
from __future__ import annotations

import torch
from torch import nn

from .dataset import NUM_CLASSES


class Block(nn.Module):
    def __init__(self, ch: int, dilation: int, kernel: int = 5, dropout: float = 0.0):
        super().__init__()
        pad = dilation * (kernel - 1) // 2
        self.conv1 = nn.Conv1d(ch, ch, kernel, padding=pad, dilation=dilation)
        self.bn1 = nn.BatchNorm1d(ch)
        self.conv2 = nn.Conv1d(ch, ch, 1)
        self.bn2 = nn.BatchNorm1d(ch)
        self.act = nn.GELU()
        self.drop = nn.Dropout(dropout)

    def forward(self, x):
        y = self.act(self.bn1(self.conv1(x)))
        y = self.drop(self.bn2(self.conv2(y)))
        return self.act(x + y)


class PatternNet(nn.Module):
    """Input [B,4,W] normalised OHLC -> heatmap logits [B,C,W], log-width [B,W], offset [B,W].

    Receptive field with kernel 5 and dilations 1,2,4,8,16,(32): 1 + 4*(1+2+4+8+16) = 125 bars (249 with 32),
    i.e. larger than the longest labelled pattern (105 bars).
    """

    def __init__(self, in_ch: int = 4, ch: int = 64, dilations=(1, 2, 4, 8, 16, 1, 2, 4), dropout: float = 0.1):
        super().__init__()
        self.stem = nn.Sequential(nn.Conv1d(in_ch, ch, 3, padding=1), nn.BatchNorm1d(ch), nn.GELU())
        self.blocks = nn.Sequential(*[Block(ch, d, dropout=dropout) for d in dilations])
        self.hm = nn.Conv1d(ch, NUM_CLASSES, 1)
        self.reg = nn.Conv1d(ch, 2, 1)
        nn.init.constant_(self.hm.bias, -2.19)         # prior p=0.1 -> stable focal-loss start

    def forward(self, x):
        h = self.blocks(self.stem(x))
        r = self.reg(h)
        return self.hm(h), r[:, 0], r[:, 1]


def count_params(m: nn.Module) -> int:
    return sum(p.numel() for p in m.parameters())
