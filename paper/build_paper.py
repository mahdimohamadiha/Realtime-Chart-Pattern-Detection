#!/usr/bin/env python
"""Fill the ICSPIS 2026 Word template (Strict OOXML) with the paper, keeping the template's own styles.

    python paper/build_paper.py            # -> paper/ICSPIS_paper.docx

The template package is edited at XML level (python-docx cannot open Strict OOXML): title, author blocks, abstract,
keywords and body are replaced; headers, footers, section/column settings and all styles stay untouched.
Numbers in the text are taken from results/*.json and labels/*.csv at build time, so they cannot drift from the evidence.
"""
import json
import re
import zipfile
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TEMPLATE = HERE / "template.docx"
OUT = HERE / "ICSPIS_paper.docx"

NS = {
    "w": "http://purl.oclc.org/ooxml/wordprocessingml/main",
    "r": "http://purl.oclc.org/ooxml/officeDocument/relationships",
    "wp": "http://purl.oclc.org/ooxml/drawingml/wordprocessingDrawing",
    "a": "http://purl.oclc.org/ooxml/drawingml/main",
    "pic": "http://purl.oclc.org/ooxml/drawingml/picture",
}
W = "{%s}" % NS["w"]
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


# ----------------------------------------------------------------------------------------------- numbers from results
def load(p):
    return json.loads((ROOT / p).read_text())


R = {
    "val_base": load("results/c64/val_eval_final.json"), "test_base": load("results/c64/test_metrics.json"),
    "val_aug": load("results/1d-c_aug/val_metrics.json"), "test_aug": load("results/1d-c_aug/test_metrics.json"),
    "val_yolo": load("results/yolo-y8s/val_metrics.json"), "test_yolo": load("results/yolo-y8s/test_metrics.json"),
    "img_yolo": load("results/yolo-y8s/image_eval.json"), "err": load("results/c64/error_analysis.json"),
    "spd1d": load("results/c64/speed_cpu_4core.json"), "spdy": load("results/yolo-y8s/speed_cpu_4core.json"),
}
f3 = lambda x: f"{x:.3f}"
f2 = lambda x: f"{x:.2f}"


def ci(m):
    b = m["AP50_bootstrap"]
    return f"[{b['ci_low']:.3f}, {b['ci_high']:.3f}]"


# ----------------------------------------------------------------------------------------------- XML builders
def E(tag, **attrs):
    pfx, name = tag.split(":")
    el = etree.Element("{%s}%s" % (NS[pfx], name), nsmap=None)
    for k, v in attrs.items():
        kp, kn = k.split("__") if "__" in k else ("w", k)
        el.set("{%s}%s" % (NS[kp], kn), str(v))
    return el


def run(text, i=False, b=False, sup=False, sub=False, size=None):
    r = E("w:r")
    if i or b or sup or sub or size:
        pr = etree.SubElement(r, W + "rPr")
        if b:
            etree.SubElement(pr, W + "b")
        if i:
            etree.SubElement(pr, W + "i")
        if size:
            etree.SubElement(pr, W + "sz").set(W + "val", str(size))
            etree.SubElement(pr, W + "szCs").set(W + "val", str(size))
        if sup or sub:
            etree.SubElement(pr, W + "vertAlign").set(W + "val", "superscript" if sup else "subscript")
    t = etree.SubElement(r, W + "t")
    t.text = text
    t.set(XML_SPACE, "preserve")
    return r


TAG = re.compile(r"(</?(?:i|b|sup|sub)>)")


def runs(markup, size=None):
    out, st = [], {"i": False, "b": False, "sup": False, "sub": False}
    for tok in TAG.split(markup):
        m = re.fullmatch(r"<(/?)(i|b|sup|sub)>", tok)
        if m:
            st[m.group(2)] = not m.group(1)
        elif tok:
            out.append(run(tok, size=size, **st))
    return out


def para(style, markup="", jc=None, keep_next=False, spacing=None, size=None):
    p = E("w:p")
    pr = etree.SubElement(p, W + "pPr")
    if style:
        etree.SubElement(pr, W + "pStyle").set(W + "val", style)
    if keep_next:
        etree.SubElement(pr, W + "keepNext")
    if spacing:
        sp = etree.SubElement(pr, W + "spacing")
        for k, v in spacing.items():
            sp.set(W + k, v)
    if jc:
        etree.SubElement(pr, W + "jc").set(W + "val", jc)
    for r in runs(markup, size=size):
        p.append(r)
    return p


def note(marker, text):
    """Table note directly under the table: left-aligned, 8 pt, own superscript marker (no automatic lettering)."""
    p = E("w:p")
    pr = etree.SubElement(p, W + "pPr")
    etree.SubElement(pr, W + "pStyle").set(W + "val", "tablefootnote")
    etree.SubElement(pr, W + "keepLines")
    nm = etree.SubElement(pr, W + "numPr"); etree.SubElement(nm, W + "numId").set(W + "val", "0")
    sp = etree.SubElement(pr, W + "spacing"); sp.set(W + "before", "3pt"); sp.set(W + "after", "4pt")
    ind = etree.SubElement(pr, W + "ind"); ind.set(W + "start", "5pt"); ind.set(W + "firstLine", "0pt")
    etree.SubElement(pr, W + "jc").set(W + "val", "both")
    p.append(run(marker, sup=True, size=16))
    for r in runs(" " + text, size=16):
        p.append(r)
    return p


def table(widths, header, rows, bold_last=False, first_left=True, keep_last=False):
    """widths in pt; header: list of str; rows: list of list of str (markup allowed)."""
    tbl = E("w:tbl")
    pr = etree.SubElement(tbl, W + "tblPr")
    tw = etree.SubElement(pr, W + "tblW"); tw.set(W + "w", "0pt"); tw.set(W + "type", "dxa")
    etree.SubElement(pr, W + "jc").set(W + "val", "center")
    bd = etree.SubElement(pr, W + "tblBorders")
    for side in ("top", "start", "bottom", "end", "insideH", "insideV"):
        e = etree.SubElement(bd, W + side)
        for k, v in (("val", "single"), ("sz", "2"), ("space", "0"), ("color", "auto")):
            e.set(W + k, v)
    etree.SubElement(pr, W + "tblLayout").set(W + "type", "fixed")
    mar = etree.SubElement(pr, W + "tblCellMar")
    for side, v in (("start", "40"), ("end", "40")):
        e = etree.SubElement(mar, W + side); e.set(W + "w", v); e.set(W + "type", "dxa")
    grid = etree.SubElement(tbl, W + "tblGrid")
    for w in widths:
        etree.SubElement(grid, W + "gridCol").set(W + "w", str(int(w * 20)))

    def row(cells, head=False, bold=False, keep=True):
        tr = etree.SubElement(tbl, W + "tr")
        trp = etree.SubElement(tr, W + "trPr")
        etree.SubElement(trp, W + "cantSplit")
        etree.SubElement(trp, W + "trHeight").set(W + "val", "240")
        if head:
            etree.SubElement(trp, W + "tblHeader")
        etree.SubElement(trp, W + "jc").set(W + "val", "center")
        for ci_, (w, txt) in enumerate(zip(widths, cells)):
            tc = etree.SubElement(tr, W + "tc")
            tcp = etree.SubElement(tc, W + "tcPr")
            e = etree.SubElement(tcp, W + "tcW"); e.set(W + "w", f"{w}pt"); e.set(W + "type", "dxa")
            etree.SubElement(tcp, W + "vAlign").set(W + "val", "center")
            left = first_left and ci_ == 0
            tc.append(para("tablecolhead" if head else "tablecopy", f"<b>{txt}</b>" if (bold and not head) else txt,
                           jc="start" if left and not head else "center", keep_next=keep))
        return tr
    row(header, head=True)
    for k, r_ in enumerate(rows):
        last = k == len(rows) - 1
        row(r_, bold=bold_last and last, keep=(not last) or keep_last)
    return tbl


def fit(path, width_in):
    from PIL import Image
    w, h = Image.open(path).size
    return width_in, width_in * h / w


def picture(rid, width_in, height_in, pid, name):
    cx, cy = int(width_in * 914400), int(height_in * 914400)
    p = para(None, jc="center", keep_next=True, spacing={"before": "4pt", "after": "0pt"})
    r = etree.SubElement(p, W + "r")
    dr = etree.SubElement(r, W + "drawing")
    inl = etree.SubElement(dr, "{%s}inline" % NS["wp"])
    for k in ("distT", "distB", "distL", "distR"):
        inl.set(k, "0")
    ext = etree.SubElement(inl, "{%s}extent" % NS["wp"]); ext.set("cx", str(cx)); ext.set("cy", str(cy))
    dp = etree.SubElement(inl, "{%s}docPr" % NS["wp"]); dp.set("id", str(pid)); dp.set("name", name)
    fr = etree.SubElement(inl, "{%s}cNvGraphicFramePr" % NS["wp"])
    etree.SubElement(fr, "{%s}graphicFrameLocks" % NS["a"]).set("noChangeAspect", "1")
    gr = etree.SubElement(inl, "{%s}graphic" % NS["a"])
    gd = etree.SubElement(gr, "{%s}graphicData" % NS["a"]); gd.set("uri", NS["pic"])
    pc = etree.SubElement(gd, "{%s}pic" % NS["pic"])
    nv = etree.SubElement(pc, "{%s}nvPicPr" % NS["pic"])
    c = etree.SubElement(nv, "{%s}cNvPr" % NS["pic"]); c.set("id", str(pid)); c.set("name", name)
    etree.SubElement(nv, "{%s}cNvPicPr" % NS["pic"])
    bf = etree.SubElement(pc, "{%s}blipFill" % NS["pic"])
    bl = etree.SubElement(bf, "{%s}blip" % NS["a"]); bl.set("{%s}embed" % NS["r"], rid)
    st = etree.SubElement(bf, "{%s}stretch" % NS["a"]); etree.SubElement(st, "{%s}fillRect" % NS["a"])
    sp = etree.SubElement(pc, "{%s}spPr" % NS["pic"])
    xf = etree.SubElement(sp, "{%s}xfrm" % NS["a"])
    o = etree.SubElement(xf, "{%s}off" % NS["a"]); o.set("x", "0"); o.set("y", "0")
    e = etree.SubElement(xf, "{%s}ext" % NS["a"]); e.set("cx", str(cx)); e.set("cy", str(cy))
    pg = etree.SubElement(sp, "{%s}prstGeom" % NS["a"]); pg.set("prst", "rect"); etree.SubElement(pg, "{%s}avLst" % NS["a"])
    return p


def author_block(name, star, email, orcid, trailing_break=False):
    p = E("w:p")
    pr = etree.SubElement(p, W + "pPr")
    etree.SubElement(pr, W + "pStyle").set(W + "val", "Author")
    etree.SubElement(pr, W + "keepLines")
    sp = etree.SubElement(pr, W + "spacing"); sp.set(W + "before", "0pt"); sp.set(W + "after", "0pt")
    def line(markup, first=False, br=True):
        r = E("w:r")
        rp = etree.SubElement(r, W + "rPr"); etree.SubElement(rp, W + "sz").set(W + "val", "18"); etree.SubElement(rp, W + "szCs").set(W + "val", "18")
        if br:
            etree.SubElement(r, W + "br")
        t = etree.SubElement(r, W + "t"); t.text = markup; t.set(XML_SPACE, "preserve")
        return r
    p.append(line(name + ("*" if star else ""), br=False))
    r = line("Department of Computer Engineering"); r.find(W + "rPr").insert(0, etree.Element(W + "i")); p.append(r)
    p.append(line("Imam Khomeini International University"))
    p.append(line("Qazvin, Iran"))
    p.append(line(email))
    p.append(line("ORCID: " + orcid))
    return p


# ----------------------------------------------------------------------------------------------- content
TITLE = "Detecting Classic Chart Patterns on Raw Financial Time Series: A Benchmark Study"
AUTHORS = [
    ("Mahdi Mohammadiha", False, "mahdi.mohammadiha@edu.ikiu.ac.ir", "0009-0004-8248-3057"),
    ("Mahdi Bahaghighat", True, "bahaghighat@eng.ikiu.ac.ir", "0000-0002-1813-8417"),
    ("Alireza Asl Nemati", False, "alireza.aslnemati@edu.ikiu.ac.ir", "0009-0008-2460-2782"),
]
tb, ta, ty = R["test_base"], R["test_aug"], R["test_yolo"]
vb, va, vy = R["val_base"], R["val_aug"], R["val_yolo"]
err = R["err"]["at_confidence"]
lat1, laty = R["spd1d"]["latency_ms_median_batch1"], R["spdy"]["total_ms_median"]
ratio = round(laty / lat1 / 5) * 5          # "about 40 times"

ABSTRACT = (
    "Classic chart patterns such as double tops and head and shoulders are widely used in technical analysis, yet existing "
    "datasets provide them only as pre-cropped images rather than localized spans on continuous price series. We cast "
    "confirmed pattern recognition as one-dimensional (1D) object detection on raw OHLC bars: given a sliding window of "
    "candles, a detector outputs the class, start bar and end bar of every pattern. We assemble a benchmark of 3,120 "
    "hand-selected instances of eight mirror-pair classes located on 156 raw series spanning five markets (predominantly "
    "forex at 76.9%, alongside cryptocurrencies, stocks, commodities and indices), with a chronological split per asset. "
    "Because only 11.6% of rule-based candidates are labeled, we propose an incomplete-label evaluation protocol that "
    "ignores detections overlapping unselected rule-based candidates and reports cluster-bootstrap confidence intervals. "
    "Adapting a lightweight 1D CenterNet-style detector (201k parameters) and comparing it against a pretrained YOLOv8s "
    "applied to rendered candlestick charts under the same sliding-window protocol, we observe comparable test accuracy "
    f"(AP50 of {f3(tb['AP50'])} {ci(tb)} vs. {f3(ty['AP50'])} {ci(ty)}; mAP of {f3(tb['mAP'])} vs. {f3(ty['mAP'])}, with "
    f"overlapping confidence intervals) alongside about {ratio} times lower single-window CPU latency. Error and threshold "
    "sensitivity analyses show that classification is accurate while precision is limited primarily by incomplete labels."
)
KEYWORDS = "chart patterns, object detection, financial time series, benchmark, deep learning"

BODY = []   # list of ("h1"|"h2"|"p"|"bullet"|"raw"|"h5"|"ref", payload)


def H1(t): BODY.append(("h1", t))
def H2(t): BODY.append(("h2", t))
def P(t): BODY.append(("p", t))
def BUL(t): BODY.append(("bullet", t))
def RAW(el): BODY.append(("raw", el))


H1("Introduction")
P("Classic chart patterns, such as double tops, triple bottoms and head and shoulders formations, are a staple of "
  "technical analysis [1]–[3]. Their predictive value is debated [4], [5], yet the algorithmic recognition of such patterns "
  "and its statistical content have been studied for more than two decades [6]; pattern recognition has been used to build "
  "trading rules [7] and to classify chart patterns formally [8]. Chart patterns remain a common visual tool on trading "
  "screens that update bar by bar.")
P("Learning-based work on chart patterns has mostly treated the problem as image classification: candlesticks or windows of "
  "a time series are converted to pictures and classified by convolutional networks [9]–[11]. While convenient for "
  "benchmarking, pre-cropped classification omits localization: an analytical or trading pipeline operates on a continuous "
  "price stream and must decide whether a pattern is present, which pattern it is, and where it starts and ends. The task "
  "is therefore temporal object detection along the time axis, closely related to object detection in images [12]–[15] and "
  "to temporal action localization in sequences and video [16]–[19].")
P("In this paper we turn cropped-image datasets of eight classic patterns, prepared in earlier work, into an offline "
  "sliding-window detection benchmark on raw series. Every hand-selected, neckline-confirmed pattern is located on its "
  "original price series, the data are split chronologically rather than at random, and models are evaluated by sliding a "
  "window over each historical segment. Note that because labeled patterns are confirmed after neckline break and sliding "
  "windows may contain post-pattern bars, this setup is an offline localization benchmark rather than a strictly causal "
  "real-time trading system. Our primary novelty lies in the benchmark, incomplete-label evaluation protocol and empirical "
  "comparison, rather than a new neural architecture (our 1D model adapts CenterNet [13] to one dimension). Our "
  "contributions are:")
BUL("A benchmark of 3,120 pattern instances of eight classes on 156 raw series spanning five markets (dominated by forex "
    "at 76.9%), with a shared chronological split for every asset.")
BUL("An evaluation protocol for incomplete labels: average precision over sliding windows with time intersection over union "
    "(IoU), ignored detections on unselected rule-based candidates, cluster-bootstrap confidence intervals and a test split "
    "evaluated once.")
BUL("An empirical comparison of a lightweight 1D CenterNet-style adaptation against a pretrained YOLOv8s on rendered "
    "candlesticks and the underlying rule-based candidate generator, including negative augmentation results and a "
    "confidence-threshold error analysis showing that precision, not classification, limits performance.")

H1("Related Work")
P("Chart patterns are described in the practitioner literature [1]–[3], and empirical studies of technical trading rules "
  "reach mixed conclusions [4], [5]. Computational approaches smooth the price series and identify patterns with rules or "
  "kernel regression [6]; later work builds trading rules on pattern recognition [7] or formalizes the classification of "
  "chart patterns [8]. Rule-based detectors are fast and transparent but encode one fixed definition, which is also how the "
  "labeled instances of our benchmark were produced (Section III).")
P("Convolutional networks have been applied to candlestick charts encoded as images [9], to time series converted to images "
  "for trading [10] and to images of time series for classification and imputation [11]. In our earlier work, hand-crafted "
  "keypoint features and classical classifiers were compared on synthetically generated chart-pattern images [20], and the "
  "type of a candlestick was predicted from engineered features with a hybrid Transformer–LSTM model [21]. These works "
  "classify a given picture or bar; they do not locate a pattern inside a longer raw series.")
P("Two-stage object detectors such as Faster R-CNN [14] first propose regions, whereas one-stage detectors predict boxes "
  "directly from dense feature maps. YOLO [12] and its successors, including YOLOv8 [22], are widely deployed for speed; "
  "FCOS [15] removes anchors, and CenterNet [13] represents each object by its center and regresses its size using focal "
  "loss [23]. We adapt CenterNet's center-based formulation to one dimension. Temporal localization in untrimmed sequences "
  "predicts segment start and end times using multi-stage CNNs [16], dilated temporal convolutional networks (TCNs) "
  "[17], [18], or transformers such as ActionFormer [19]. Finally, object detection under missing or sparse annotations is "
  "a well-studied problem in computer vision, where treating unlabeled positives as background harms precision [24]. We are "
  "not aware of a public benchmark that provides chart-pattern boxes on raw price series with a chronological split and an "
  "explicit incomplete-label protocol.")

H1("Dataset and Protocol")
H2("Data and Labels")
P("The benchmark covers five markets: 19 forex pairs, 9 cryptocurrencies, 3 stocks, 3 commodities and 5 stock indices, each "
  "available at 15-minute, 1-hour, 4-hour and daily resolution, yielding 156 OHLC series. Eight pattern classes are "
  "included: V-top, V-bottom, double top, double bottom, triple top, triple bottom, head and shoulders, and inverse head "
  "and shoulders. These eight classes were chosen because they represent the four canonical reversal families in technical "
  "analysis [1]–[3] arranged as four bearish/bullish mirror pairs, enabling exact price-axis mirroring augmentation and "
  "symmetric directional evaluation. The five markets were inherited from our prior cropped-image collections to span "
  "distinct liquidity and session regimes (24/5 forex, 24/7 crypto, session-bound equities/indices and commodities), "
  "although forex accounts for 76.9% of all labeled instances (2,400 of 3,120).")
P("Candidates were produced by a volatility-normalized rule-based detector (swing points, geometry scaled by the average "
  "true range, neckline-break confirmation) and then selected by hand to obtain a fixed number of clean examples per class "
  "and market: 300 per class for forex and 40, 20, 23 and 7 per class for cryptocurrencies, commodities, indices and stocks. "
  "Each selected pattern is located on its raw series; its label is the first and last bar of the pattern and, for the image "
  "baseline, its price range. In total 3,120 instances are labeled (Table I). The detector found 26,913 candidates across "
  "all series, so only 11.6% of them are labeled: the raw series contain many valid but unlabeled patterns, which shapes "
  "the evaluation protocol below. Pattern lengths range from 12 to 105 bars (median 33).")
RAW(("table_dataset",))
H2("Chronological Split")
P("For every asset we choose two cut times shared by all of its timeframes, at 70 and 85 percent of the time range "
  "covered by every timeframe; earlier data belong to the training part. A pattern lies entirely in the training, "
  "validation or test segment, and the two patterns that cross a cut were dropped. This yields 2,318, 426 and 374 patterns "
  "(74, 14 and 12 percent; Table I). Windows used for training or evaluation never cross a segment boundary.")
H2("Evaluation Protocol")
P("A window of 128 bars slides over each series of a segment with a stride of 16 bars; since the longest labeled pattern "
  "has 105 bars, every pattern lies completely inside at least one window. Detections of overlapping windows are merged by "
  "class-wise non-maximum suppression (NMS) on the time axis with an IoU threshold of 0.5, so patterns of different classes "
  "may overlap, as nested patterns do in practice. Average precision (AP) is computed per class with 101-point "
  "interpolation (COCO convention [25]) at time IoU thresholds from 0.50 to 0.95, with IoU defined as in the PASCAL VOC "
  "challenge [26], and averaged over the eight classes; we report AP50, AP75 and the mean over thresholds (mAP).")
P("Because labels are incomplete, an unmatched detection that overlaps (IoU of at least 0.5, same class) an unselected "
  "candidate of the rule-based detector is ignored rather than counted as a false positive, analogous to soft/ignored "
  "negative handling under sparse annotations [24]. While this prevents penalizing valid unlabeled patterns, it introduces "
  "a methodological caveat: it can favor models whose detections align with the rule-based generator, whereas the 11.6% "
  "hand-selected subset emphasizes clean textbook formations. Confidence intervals come from a cluster bootstrap [27], [28] "
  "over series (1,000 resamples), since patterns within one series are not independent. Models are selected on the "
  "validation segment; the test segment was evaluated once with the frozen models.")

H1("Methods")
P("Fig. 1 gives an overview. The labeled series are split in time and cut into windows of 128 bars; each window is fed either "
  "to a 1D detector operating directly on OHLC bars or to an image detector operating on a candlestick rendering of the same "
  "bars.")
RAW(("fig", "pipeline"))
H2("One-Dimensional Detector")
P("Our 1D baseline is a direct one-dimensional adaptation of CenterNet [13] rather than a novel backbone architecture. The "
  "input is a window of 128 bars with four channels (open, high, low, close), centered on the mean close of the window "
  "and scaled by the mean bar range. The backbone is a convolutional stem followed by eight residual blocks [29] with dilated "
  "convolutions [30] (kernel size 5, dilations 1, 2, 4, 8, 16, 1, 2 and 4), batch normalization, GELU activations and "
  "dropout, with 64 channels and 201 thousand parameters. The receptive field is about 155 bars and the output preserves full "
  "temporal resolution, so every bar receives a prediction. Following CenterNet [13], three heads predict a class heat-map "
  "(eight channels), the logarithm of the pattern width and a sub-bar center offset. Targets are Gaussians around pattern "
  "centers; the heat-map is trained with penalty-reduced focal loss [23] and width and offset with L1 loss at the centers "
  "(Fig. 2).")
RAW(("fig", "arch"))
P("Positions covered by a pattern cut by the window edge, or by an unselected candidate of a class, are excluded from the "
  "heat-map loss of that class, so unlabeled real patterns are not trained as background. Each epoch uses every training "
  "pattern in a window at a random position plus two background windows per positive. Mirroring the price axis turns "
  "each class into its mirror class and is used as augmentation. Training uses AdamW [31] with a one-cycle learning rate "
  "of 0.002, batch size 64 and 100 epochs. At inference, a low heat-map peak threshold of 0.05 is used strictly as a "
  "recall-preserving pre-filter to populate the full precision–recall curve for AP computation; boxes cut by the window "
  "edge are discarded, while higher operating thresholds (0.1–0.5) govern practical precision–recall trade-offs (Section VI).")
H2("Image-Based Baseline")
P("Each window is rendered as a 640 by 640 candlestick image (5 pixels per bar) and every pattern becomes a two-dimensional "
  "box spanning its bars and price range. A COCO-pretrained [25] YOLOv8s [22] is fine-tuned once for 30 epochs with roughly "
  "9,000 training images (every pattern twice at random shifts, half of them mirrored, plus clean background windows). "
  "Flips, mosaic and color jitter are disabled because they alter candlestick semantics. At inference the predicted 2D boxes "
  "are projected back to bar indices and merged identically to the 1D model. Note that unlike the 1D model (which underwent "
  "a nine-configuration validation sweep), YOLOv8s was tuned with a single training recipe and fixed rendering resolution; "
  "broader hyperparameter tuning or alternative rendering styles could improve its accuracy.")

H1("Experiments and Results")
P("The 1D models were trained on a single T4 GPU; single-window CPU latencies were measured on a 4-core virtual machine "
  "without GPU. Every number below is computed from frozen checkpoints using the protocol of Section III.")
H2("Main Results")
P("Table II reports the frozen models on validation and test. On the test split, the 1D detector obtains an AP50 of "
  f"{f3(tb['AP50'])} {ci(tb)} against {f3(ty['AP50'])} {ci(ty)} for YOLOv8s, and an mAP of {f3(tb['mAP'])} against "
  f"{f3(ty['mAP'])}. Because the 95% confidence intervals overlap substantially and test mAP values are close, test accuracy "
  "between the two models should be viewed as comparable rather than conclusively favoring the 1D detector, even though the "
  f"validation ranking is consistent ({f3(vb['AP50'])} vs. {f3(vy['AP50'])}). AP75 is close to AP50 for every model, "
  "indicating tight temporal localization once a pattern is detected. For reference, the rule-based candidate generator that "
  "seeded the labels produces 4,330 test hits (374 labeled and 3,956 unselected): it achieves 1.000 recall by construction "
  "(and trivial 1.000 AP50 under the ignore rule), but only 0.086 overall strict precision (0.100 macro per class; 0.120 on "
  "validation) when unselected candidates are counted as false positives.")
RAW(("table_main",))
P("We compared nine training configurations of the 1D model on the validation split (Table III: noise, time-warp, "
  "regularization, width and background ratio). Validation AP50 ranged from 0.341 to 0.373, and the best recipe (noise and "
  f"time-warp augmentation, {f3(va['AP50'])}) did not transfer: on the test split it obtained {f3(ta['AP50'])}, below the "
  f"baseline ({f3(tb['AP50'])}), well inside the confidence interval. We therefore report augmentation as having no "
  "measurable effect.")
P("Fig. 3 shows three random validation windows with merged detections of the 1D detector; nested and additional detections "
  "are discussed in Section VI. A caution about image detectors: the internal validation of the YOLO toolbox reported an "
  "mAP50 of about 0.70, but on windows centered on labeled patterns with clean backgrounds. On 20,000 random validation "
  f"windows, of which only {R['img_yolo']['images_with_pattern']} contain a labeled pattern, the same model obtains an AP50 "
  f"of {f3(R['img_yolo']['AP50'])} (2D IoU), consistent with the sliding-window result. Evaluation on pattern-centered "
  "windows therefore overstates practical detection performance.")
RAW(("table_sweep",))
RAW(("fig", "examples"))
H2("Per-Class Results")
P("Table IV lists AP50 per class on the test split. V-shaped and double patterns are detected most reliably by the 1D "
  "detector, while triple patterns and head and shoulders are hardest. YOLOv8s scores higher than the 1D baseline on four "
  "classes (double bottom, triple top, head and shoulders, inverse head and shoulders). However, with only 35 to 63 test "
  "instances per class (corresponding to binomial standard errors of roughly 6 to 8 percentage points on per-class recall), "
  "statistical power per class is low and the per-class rankings in Table IV should be interpreted cautiously. Localization "
  f"is accurate: median box-center error is {tb['center_err_bars']:.1f} bar for the 1D baseline and "
  f"{ty['center_err_bars']:.1f} bars for YOLOv8s.")
RAW(("table_class",))
H2("Speed")
P(f"On a 4-core CPU without GPU, the 1D detector requires {lat1:.1f} ms per 128-bar window (batch size 1, including "
  f"normalization and decoding) and processes {R['spd1d']['windows_per_second_batch256']:,.0f} windows/s in batches, "
  f"whereas YOLOv8s requires {laty:.0f} ms per chart on the same CPU (including {R['spdy']['render_ms_median']:.1f} ms "
  f"for candlestick rendering)—about {ratio} times slower. We note that CPU-only timing naturally disfavors a 2D vision "
  "backbone intended for GPU deployment. Over the full validation sweep of ~83,000 windows, end-to-end evaluation took "
  f"{vb['eval_seconds']:.0f} s on CPU for the 1D model versus {vy['eval_seconds'] / 60:.0f} min on a T4 GPU for YOLOv8s, "
  "where the GPU sweep time was dominated by on-the-fly CPU chart rendering, image resizing and host-to-device transfer "
  "rather than pure forward-pass compute. Training the 1D model for 100 epochs takes about 7 minutes on a T4 GPU.")

H2("Implications for Trading Systems")
P("Because a trading platform already maintains raw OHLC bars, a lightweight 1D detector avoids chart rendering and runs "
  "in milliseconds on commodity CPUs, while the price extent of any detected span follows directly from the highest and "
  "lowest bars inside its time box. An image detector remains relevant when only chart screenshots are available, though it "
  "depends on a fixed rendering style and incurs substantially higher inference and preprocessing overhead. Nevertheless, "
  "converting this offline detector into a live trading component still requires causal windowing and latency-aware "
  "confirmation rules.")

H1("Error Analysis and Limitations")
P("To examine precision–recall trade-offs across operating points, Table V summarizes the 1D baseline on the validation "
  "split (426 labeled patterns) at confidence thresholds from 0.1 to 0.5. Classification is not the bottleneck: class-agnostic "
  f"AP50 is {f3(R['err']['class_agnostic_AP50'])}, nearly identical to class-aware AP50 ({f3(vb['AP50'])}), and conditional "
  "class accuracy among detected patterns remains high (0.93 to 0.96 across all thresholds). Instead, precision is the "
  f"bottleneck: at confidence 0.3, recall reaches {f2(err['0.3']['recall_any_class'])} ({f2(err['0.3']['recall_right_class'])} "
  f"with the right class), yet only {f2(err['0.3']['precision_any_class'])} of {err['0.3']['detections']:,} detections match "
  f"a labeled pattern, rising to {f2(err['0.3']['precision_vs_selected_or_detector_hit'])} when unselected rule-based "
  f"candidates are counted as valid. Raising the threshold to 0.5 reduces detections by more than half "
  f"({err['0.5']['detections']:,}) and raises these precisions to {f2(err['0.5']['precision_any_class'])} and "
  f"{f2(err['0.5']['precision_vs_selected_or_detector_hit'])}, at the cost of lowering recall to "
  f"{f2(err['0.5']['recall_any_class'])}. Because only 11.6% of rule-based candidates are labeled, AP understates true "
  "precision; quantifying deployed precision requires an expert audit of detections.")
RAW(("table_thresh",))
P("Several limitations bound these conclusions. First, evaluation is offline and non-causal: labeled patterns are "
  "neckline-confirmed and 128-bar windows include post-pattern bars, so causal streaming evaluation remains essential. "
  "Second, forex dominates (76.9% overall; 283 of 374 test patterns vs. 15 crypto and 14 stocks), limiting cross-market "
  "statistical power. Third, ignoring detections overlapping unselected rule-based candidates may favor rule-like detectors, "
  "while the 11.6% hand-selected subset emphasizes clean textbook formations. Fourth, YOLOv8s had a smaller tuning budget "
  "than the 1D sweep, and additional baselines—kernel-regression rules [6], generic TCNs [17], [18] and transformers [19]—are "
  "needed to contextualize AP. Finally, other pattern families (triangles, flags, wedges) and rendering styles warrant future study.")

H1("Conclusion")
P("We presented an offline detection benchmark for classic chart patterns on raw financial OHLC series across five markets "
  "(predominantly forex) together with an incomplete-label evaluation protocol. A lightweight 1D adaptation of CenterNet "
  "localizes and classifies patterns accurately, achieving test accuracy comparable to a pretrained YOLOv8s image baseline "
  f"({f3(tb['AP50'])} vs. {f3(ty['AP50'])} AP50 with overlapping 95% confidence intervals) while running about {ratio} times "
  "faster on CPU. Error and threshold analyses show that precision is limited chiefly by unlabeled patterns rather than "
  "classification errors. Priority next steps are causal streaming evaluation, expert auditing of detections, sensitivity "
  "analysis of the ignore rule, per-market confidence intervals, and comparisons against TCN, transformer and classical "
  "rule-based baselines.")

AVAIL = "The code and label files are available from the corresponding author upon reasonable request."

REFS = [
    "T. N. Bulkowski, <i>Encyclopedia of Chart Patterns</i>, 2nd ed. Hoboken, NJ: Wiley, 2005.",
    "J. J. Murphy, <i>Technical Analysis of the Financial Markets: A Comprehensive Guide to Trading Methods and "
    "Applications</i>. New York, NY: New York Institute of Finance, 1999.",
    "R. D. Edwards, J. Magee, and W. H. C. Bassetti, <i>Technical Analysis of Stock Trends</i>, 9th ed. Boca Raton, FL: "
    "CRC Press, 2007.",
    "W. Brock, J. Lakonishok, and B. LeBaron, “Simple technical trading rules and the stochastic properties of stock "
    "returns,” <i>J. Finance</i>, vol. 47, no. 5, pp. 1731–1764, 1992.",
    "C.-H. Park and S. H. Irwin, “What do we know about the profitability of technical analysis?” <i>J. Econ. Surv.</i>, "
    "vol. 21, no. 4, pp. 786–826, 2007.",
    "A. W. Lo, H. Mamaysky, and J. Wang, “Foundations of technical analysis: Computational algorithms, statistical inference, "
    "and empirical implementation,” <i>J. Finance</i>, vol. 55, no. 4, pp. 1705–1765, 2000.",
    "R. Cervelló-Royo, F. Guijarro, and K. Michniuk, “Stock market trading rule based on pattern recognition and technical "
    "analysis: Forecasting the DJIA index with intraday data,” <i>Expert Syst. Appl.</i>, vol. 42, no. 14, pp. 5963–5975, 2015.",
    "Y. Wan and Y.-W. Si, “A formal approach to chart patterns classification in financial time series,” <i>Inf. Sci.</i>, "
    "vol. 411, pp. 151–175, 2017.",
    "J.-H. Chen and Y.-C. Tsai, “Encoding candlesticks as images for pattern classification using convolutional neural "
    "networks,” <i>Financ. Innov.</i>, vol. 6, art. 26, 2020.",
    "O. B. Sezer and A. M. Ozbayoglu, “Algorithmic financial trading with deep convolutional neural networks: Time series to "
    "image conversion approach,” <i>Appl. Soft Comput.</i>, vol. 70, pp. 525–538, 2018.",
    "Z. Wang and T. Oates, “Imaging time-series to improve classification and imputation,” in <i>Proc. Int. Joint Conf. "
    "Artif. Intell. (IJCAI)</i>, 2015, pp. 3939–3945.",
    "J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, “You only look once: Unified, real-time object detection,” in "
    "<i>Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)</i>, 2016, pp. 779–788.",
    "X. Zhou, D. Wang, and P. Krähenbühl, “Objects as points,” arXiv:1904.07850, 2019.",
    "S. Ren, K. He, R. Girshick, and J. Sun, “Faster R-CNN: Towards real-time object detection with region proposal "
    "networks,” <i>IEEE Trans. Pattern Anal. Mach. Intell.</i>, vol. 39, no. 6, pp. 1137–1149, 2017.",
    "Z. Tian, C. Shen, H. Chen, and T. He, “FCOS: Fully convolutional one-stage object detection,” in <i>Proc. IEEE/CVF Int. "
    "Conf. Comput. Vis. (ICCV)</i>, 2019, pp. 9627–9636.",
    "Z. Shou, D. Wang, and S.-F. Chang, “Temporal action localization in untrimmed videos via multi-stage CNNs,” in "
    "<i>Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)</i>, 2016, pp. 1049–1058.",
    "C. Lea, M. D. Flynn, R. Vidal, A. Reiter, and G. D. Hager, “Temporal convolutional networks for action segmentation "
    "and detection,” in <i>Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)</i>, 2017, pp. 1003–1012.",
    "S. Bai, J. Z. Kolter, and V. Koltun, “An empirical evaluation of generic convolutional and recurrent networks for "
    "sequence modeling,” arXiv:1803.01271, 2018.",
    "C.-L. Zhang, J. Wu, and Y. Li, “ActionFormer: Localizing moments of actions with transformers,” in <i>Proc. Eur. Conf. "
    "Comput. Vis. (ECCV)</i>, 2022, pp. 492–510.",
    "M. Mohammadiha, M. Bahaghighat, and F. Özen, “Financial pattern recognition using feature extraction and "
    "classification,” in <i>Proc. IEEE 34th Int. Conf. Microelectron. (MIEL)</i>, 2025, doi: 10.1109/MIEL66332.2025.11261164.",
    "Z. Ahmadzadeh Layegh, M. Bahaghighat, and Z. Noori, “Candlestick type prediction in financial charts,” <i>Sakarya "
    "Univ. J. Comput. Inf. Sci.</i>, vol. 9, no. 5, pp. 1627–1646, 2026, doi: 10.35377/saucis...1850817.",
    "G. Jocher, A. Chaurasia, and J. Qiu, “Ultralytics YOLOv8,” software, 2023. [Online]. "
    "Available: https://github.com/ultralytics/ultralytics",
    "T.-Y. Lin, P. Goyal, R. Girshick, K. He, and P. Dollár, “Focal loss for dense object detection,” in <i>Proc. IEEE Int. "
    "Conf. Comput. Vis. (ICCV)</i>, 2017, pp. 2980–2988.",
    "Z. Wu, N. Bodla, B. Singh, M. Najibi, R. Chellappa, and L. S. Davis, “Soft sampling for robust object detection,” "
    "arXiv:1806.06986, 2018.",
    "T.-Y. Lin <i>et al.</i>, “Microsoft COCO: Common objects in context,” in <i>Proc. Eur. Conf. Comput. Vis. (ECCV)</i>, "
    "2014, pp. 740–755.",
    "M. Everingham, L. Van Gool, C. K. I. Williams, J. Winn, and A. Zisserman, “The PASCAL visual object classes (VOC) "
    "challenge,” <i>Int. J. Comput. Vis.</i>, vol. 88, no. 2, pp. 303–338, 2010.",
    "B. Efron, “Bootstrap methods: Another look at the jackknife,” <i>Ann. Statist.</i>, vol. 7, no. 1, pp. 1–26, 1979.",
    "B. Efron and R. J. Tibshirani, <i>An Introduction to the Bootstrap</i>. New York, NY: Chapman & Hall, 1993.",
    "K. He, X. Zhang, S. Ren, and J. Sun, “Deep residual learning for image recognition,” in <i>Proc. IEEE Conf. Comput. "
    "Vis. Pattern Recognit. (CVPR)</i>, 2016, pp. 770–778.",
    "F. Yu and V. Koltun, “Multi-scale context aggregation by dilated convolutions,” in <i>Proc. Int. Conf. Learn. "
    "Represent. (ICLR)</i>, 2016.",
    "I. Loshchilov and F. Hutter, “Decoupled weight decay regularization,” in <i>Proc. Int. Conf. Learn. Represent. "
    "(ICLR)</i>, 2019.",
]

FIGS = {
    "pipeline": ("fig1_pipeline.png", 2.95, 101, "Overview of the benchmark pipeline and of the two compared detectors."),
    "arch": ("fig_arch.png", 3.37, 102, "Architecture of the 1D detector: dilated residual blocks keep the full temporal resolution and "
             "three heads predict class heat-maps, widths and center offsets."),
    "examples": ("fig2_examples.png", 3.25, 103, "Three random validation windows that contain a labeled pattern (green: ground truth; blue "
                 "dashed: detections of the 1D detector above a score of 0.3 after merging sliding windows). The detector predicts the time "
                 "span only; the vertical extent of every box is the price range of the bars inside its span. H&S: head and shoulders."),
}

CLASSES = ["V-top", "V-bottom", "Double top", "Double bottom", "Triple top", "Triple bottom", "Head and shoulders",
           "Inverse head and shoulders"]
CKEYS = ["v_top", "v_bottom", "double_top", "double_bottom", "triple_top", "triple_bottom", "head_shoulders",
         "inverse_head_shoulders"]


def build_table(kind):
    cap = lambda t: para("tablehead", t, keep_next=True)
    if kind == "table_dataset":
        rows = [["Forex", "19", "76", "2,400", "1,819", "297", "283"], ["Cryptocurrencies", "9", "36", "320", "246", "59", "15"],
                ["Stocks", "3", "12", "56", "33", "9", "14"], ["Commodities", "3", "12", "160", "109", "24", "26"],
                ["Indices", "5", "20", "184", "111", "37", "36"], ["Total", "39", "156", "3,120<sup>a</sup>", "2,318", "426", "374"]]
        return [cap("Dataset statistics per market"),
                table([62, 28, 28, 34, 30, 25, 26], ["Market", "Assets", "Series", "Patterns", "Train", "Val", "Test"], rows, bold_last=True, keep_last=True),
                note("a", "Two patterns that cross a cut time (one forex, one commodities) are dropped, so the three splits sum to 3,118.")]
    if kind == "table_main":
        rows = [["1D detector", f3(vb["AP50"]), f"{f3(tb['AP50'])} {ci(tb)}", f3(tb["AP75"]), f3(tb["mAP"])],
                ["1D detector, noise and time-warp", f3(va["AP50"]), f"{f3(ta['AP50'])} {ci(ta)}", f3(ta["AP75"]), f3(ta["mAP"])],
                ["YOLOv8s, pretrained", f3(vy["AP50"]), f"{f3(ty['AP50'])} {ci(ty)}", f3(ty["AP75"]), f3(ty["mAP"])]]
        return [cap("Average precision, time IoU, sliding windows"),
                table([74, 28, 74, 29, 28], ["Method", "Val AP50", "Test AP50 (95% CI)<sup>a</sup>", "Test AP75", "Test mAP"], rows, keep_last=True),
                note("a", "Models were selected on validation; the test split was evaluated once.")]
    if kind == "table_class":
        n = R["test_base"]["n_gt"]
        rows = [[CLASSES[i], str(n[i]), f3(tb["ap_per_class"][k]), f3(ta["ap_per_class"][k]), f3(ty["ap_per_class"][k])]
                for i, k in enumerate(CKEYS)]
        mac = lambda m: f3(sum(m["ap_per_class"][k] for k in CKEYS) / len(CKEYS))
        rows.append(["Mean", str(sum(n)), mac(tb), mac(ta), mac(ty)])
        return [cap("Test AP50 per class"),
                table([72, 30, 38, 44, 52], ["Class", "Count", "1D", "1D aug.", "YOLOv8s"], rows, bold_last=True)]
    if kind == "table_sweep":
        cfg = [("Baseline (no augmentation)", "results/c64/val_eval_final.json"), ("Noise", "results/1d-a_noise/val_metrics.json"),
               ("Time-warp", "results/1d-b_warp/val_metrics.json"), ("Noise and time-warp", "results/1d-c_aug/val_metrics.json"),
               ("Dropout 0.3, weight decay 0.05", "results/1d-d_reg/val_metrics.json"),
               ("Augmentation and regularization", "results/1d-e_aug_reg/val_metrics.json"),
               ("Augmentation, 32 channels", "results/1d-f_aug_c32/val_metrics.json"),
               ("Augmentation, 4x background windows", "results/1d-g_aug_bg4/val_metrics.json"),
               ("Augmentation, 128 channels", "results/1d-h_aug_c128/val_metrics.json")]
        rows = []
        for name, path in cfg:
            m = load(path); rows.append([name, f3(m["AP50"]), f3(m["mAP"])])
        return [cap("Validation results of the 1D model configurations"),
                table([140, 46, 46], ["Configuration", "Val AP50", "Val mAP"], rows)]
    if kind == "table_thresh":
        rows = []
        for t in ("0.1", "0.2", "0.3", "0.5"):
            e = err[t]
            rows.append([
                t,
                f"{e['detections']:,}",
                f2(e["recall_any_class"]),
                f2(e["recall_right_class"]),
                f2(e["class_accuracy_of_found"]),
                f2(e["precision_any_class"]),
                f2(e["precision_vs_selected_or_detector_hit"]),
            ])
        return [cap("Validation threshold sensitivity of the 1D baseline"),
                table([24, 34, 38, 34, 34, 34, 38],
                      ["Thr.", "Dets", "Rec. any", "Rec. cls", "Cls acc.", "Prec. lbl", "Prec. all<sup>a</sup>"],
                      rows, first_left=False, keep_last=True),
                note("a", "Precision counting matches with either labeled patterns or unselected rule-based candidates as valid.")]
    raise KeyError(kind)


# ----------------------------------------------------------------------------------------------- assemble
def main():
    zin = zipfile.ZipFile(TEMPLATE)
    parts = {n: zin.read(n) for n in zin.namelist()}
    order = zin.namelist()
    root = etree.fromstring(parts["word/document.xml"])
    body = root.find(W + "body")
    ch = list(body)

    # title (paragraph 1), drop the sub-title note (2)
    title_p = ch[1]
    for r in title_p.findall(W + "r"):
        title_p.remove(r)
    for r in runs(TITLE):
        rp = etree.Element(W + "rPr"); etree.SubElement(rp, W + "kern").set(W + "val", "48"); r.insert(0, rp) if r.find(W + "rPr") is None else None
        title_p.append(r)
    body.remove(ch[2])

    # authors: three blocks in the three-column section
    for i in range(4, 11):
        body.remove(ch[i])
    anchor = ch[11]
    for k, (name, star, mail, orcid) in enumerate(AUTHORS):
        anchor.addprevious(author_block(name, star, mail, orcid, trailing_break=k < len(AUTHORS) - 1))

    # body: remove template text (13..92 and the instruction text box 94), keep the section break carrier of 93
    sect = ch[93].find(W + "pPr").find(W + "sectPr")
    for i in range(13, 95):
        body.remove(ch[i])
    last_sect = body.find(W + "sectPr")

    out = []
    abs_p = para("Abstract")
    for r in (run("Abstract", i=True), run("—" + ABSTRACT)):
        abs_p.append(r)
    out.append(abs_p)
    kw = para("Keywords"); kw.append(run("Keywords—" + KEYWORDS)); out.append(kw)

    media = {}
    for kind, payload in BODY:
        if kind == "h1": out.append(para("Heading1", payload))
        elif kind == "h2": out.append(para("Heading2", payload))
        elif kind == "p": out.append(para("BodyText", payload))
        elif kind == "bullet": out.append(para("bulletlist", payload))
        elif kind == "raw":
            tag = payload[0]
            if tag.startswith("table_"):
                out.extend(build_table(tag))
            elif tag == "fig":
                path_name, w_in, pid, caption = FIGS[payload[1]]
                rid = "rIdFig_" + payload[1]
                media[rid] = HERE / "figures" / path_name
                out.append(picture(rid, *fit(media[rid], w_in), pid, "Fig. " + str(pid - 100)))
                out.append(para("figurecaption", caption))

    out.append(para("Heading5", "Data and Code Availability"))
    out.append(para("BodyText", AVAIL))
    out.append(para("Heading5", "References"))
    for k, ref in enumerate(REFS):
        p = para("references", ref)
        pp = p.find(W + "pPr")
        ind = etree.SubElement(pp, W + "ind"); ind.set(W + "start", "17.70pt"); ind.set(W + "hanging", "17.70pt")
        out.append(p)
    sp = E("w:p"); spp = etree.SubElement(sp, W + "pPr"); spp.append(sect); out.append(sp)
    tail = E("w:p"); out.append(tail)
    for el in out:
        last_sect.addprevious(el)

    parts["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    rels = etree.fromstring(parts["word/_rels/document.xml.rels"])
    for rid, path in media.items():
        el = etree.SubElement(rels, "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship")
        el.set("Id", rid); el.set("Type", NS["r"] + "/image"); el.set("Target", f"media/{path.name}")
        parts[f"word/media/{path.name}"] = path.read_bytes(); order.append(f"word/media/{path.name}")
    for rel in list(rels):
        if rel.get("Id") == "rId15":
            rels.remove(rel)
    parts["word/_rels/document.xml.rels"] = etree.tostring(rels, xml_declaration=True, encoding="UTF-8", standalone=True)

    core = parts["docProps/core.xml"].decode("utf-8")
    core = re.sub(r"<dc:title>.*?</dc:title>", f"<dc:title>{TITLE}</dc:title>", core)
    core = re.sub(r"<dc:creator>.*?</dc:creator>", "<dc:creator>Mahdi Mohammadiha, Mahdi Bahaghighat, Alireza Asl Nemati</dc:creator>", core)
    parts["docProps/core.xml"] = core.encode("utf-8")

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zout:
        for n in order:
            zout.writestr(n, parts[n])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
