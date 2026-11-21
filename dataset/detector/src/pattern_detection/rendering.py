"""Export of the isolated candlestick pattern images."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from PIL import Image

__all__ = ["pattern_file_stem", "csv_folder_for", "render_pattern_image", "export_pattern_csv"]


def pattern_file_stem(number, label):
    """File name (without extension) of one exported pattern: ``0001_AUDCAD_1D``.

    Order: running number, asset, timeframe. `number` is the running number over the whole batch (every image of
    a pattern folder has its own number; the last number equals the total image count). The image (``.png``)
    and the OHLCV table (``.csv``) of a pattern share this stem. Numbers above 9999 simply get more digits.
    """
    return f"{int(number):04d}_{label}"


def csv_folder_for(image_dir):
    """Folder that holds the OHLCV CSVs of the images in `image_dir`: ``double_top_patterns`` -> ``double_top_patterns_csv``.

    Images and their CSVs live in two sibling folders and keep the SAME file name (``0001_AUDCAD_1D.png`` and
    ``0001_AUDCAD_1D.csv``).
    """
    image_dir = Path(image_dir)
    return image_dir.with_name(f"{image_dir.name}_csv")


def render_pattern_image(window, path, size=224, dpi=100):
    """Save a clean candlestick image of `window` as a size x size PNG.

    No axes, title, grid, markers or lines - just candles. The price axis is scaled to the
    window's own High/Low range, so every pattern fills the image the same way regardless of
    the instrument or price level.
    """
    o, h, l, c = (window[k].to_numpy(dtype=float) for k in ("Open", "High", "Low", "Close"))
    n = len(window)
    x = np.arange(n)
    lo, hi = float(l.min()), float(h.max())
    span = (hi - lo) or max(abs(hi) * 1e-4, 1e-9)

    fig = Figure(figsize=(size / dpi, size / dpi), dpi=dpi, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])  # axes fill the whole image, no margins
    ax.set_axis_off()
    colors = np.where(c >= o, "#2e9e5b", "#d64545")
    ax.vlines(x, l, h, colors=colors, linewidth=0.9, zorder=2)  # wicks
    body = np.maximum(np.abs(c - o), span * 0.004)  # doji candles stay visible
    ax.bar(x, body, bottom=np.minimum(o, c), width=0.7, color=colors, zorder=3)  # bodies
    ax.set_xlim(-0.8, n - 0.2)
    ax.set_ylim(lo - 0.06 * span, hi + 0.06 * span)
    fig.savefig(path, dpi=dpi, facecolor="white")

    with Image.open(path) as im:  # guarantee exactly size x size RGB
        im = im.convert("RGB")
        if im.size != (size, size):
            im = im.resize((size, size), Image.LANCZOS)
        im.save(path)


def export_pattern_csv(window, path):
    """Save the OHLCV bars of `window` (exactly the bars drawn in the pattern image) as a CSV file.

    Columns: ``Datetime, Open, High, Low, Close`` plus ``Volume`` when the source data has it.
    Helper columns of the detector (ATR, BodyHigh, BodyLow) are not written.
    """
    columns = [c for c in ("Open", "High", "Low", "Close", "Volume") if c in window.columns]
    window[columns].to_csv(path, index=True, index_label="Datetime", lineterminator="\n")
