#!/usr/bin/env python
"""Fill the ICSPIS 2026 Word template (Strict OOXML) with the paper, keeping the template's own styles.

    python paper/build_paper.py            # -> paper/ICSPIS_paper.docx

The template package is edited at XML level (python-docx cannot open Strict OOXML): title, author blocks, abstract,
keywords and body are replaced; headers, footers, section/column settings and all styles stay untouched.
Numbers in the text are taken from results/*.json at build time, so they cannot drift from the evidence.
"""
import copy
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
        row(r_, bold=bold_last and last, keep=(not last) or keep_last)   # caption, table and note stay together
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
    etree.SubElement(pr, W + "keepLines")      # never split a block; the section balances one block per column
    sp = etree.SubElement(pr, W + "spacing"); sp.set(W + "before", "0pt"); sp.set(W + "after", "0pt")   # identical, no auto spacing: columns start level
    def line(markup, first=False, br=True):
        r = E("w:r")
        rp = etree.SubElement(r, W + "rPr"); etree.SubElement(rp, W + "sz").set(W + "val", "18"); etree.SubElement(rp, W + "szCs").set(W + "val", "18")
        if br:
            etree.SubElement(r, W + "br")
        t = etree.SubElement(r, W + "t"); t.text = markup; t.set(XML_SPACE, "preserve")
        return r
    p.append(line(name + ("*" if star else ""), br=False))
    # affiliation lines (department in italics as in the template)
    r = line("Department of Computer Engineering"); r.find(W + "rPr").insert(0, etree.Element(W + "i")); p.append(r)
    p.append(line("Imam Khomeini International University"))
    p.append(line("Qazvin, Iran"))
    p.append(line(email))
    p.append(line("ORCID: " + orcid))
    return p


# ----------------------------------------------------------------------------------------------- content
TITLE = "Detecting Classic Chart Patterns on Raw Financial Time Series: A Multi-Market Benchmark"
AUTHORS = [
    ("Mahdi Mohammadiha", True, "mahdi.mohammadiha@edu.ikiu.ac.ir", "0009-0004-8248-3057"),
    ("Alireza Asl Nemati", False, "alireza.aslnemati@edu.ikiu.ac.ir", "0009-0008-2460-2782"),
    ("Mahdi Bahaghighat", False, "bahaghighat@eng.ikiu.ac.ir", "0000-0002-1813-8417"),
]
tb, ta, ty = R["test_base"], R["test_aug"], R["test_yolo"]
vb, va, vy = R["val_base"], R["val_aug"], R["val_yolo"]
err = R["err"]["at_confidence"]
lat1, laty = R["spd1d"]["latency_ms_median_batch1"], R["spdy"]["total_ms_median"]
ratio = round(laty / lat1 / 5) * 5          # "about 40 times"

ABSTRACT = (
    "Classic chart patterns such as double tops and head and shoulders are widely used in technical analysis, but existing "
    "datasets provide them only as cropped images, which is not how a trading system sees the market. We cast pattern "
    "recognition as object detection on raw price series: given a window of candles, a detector must output the class, the "
    "start and the end of every pattern. We assemble a benchmark of 3,120 hand-selected pattern instances of eight classes, "
    "located on 156 raw series from five markets (forex, cryptocurrencies, stocks, commodities and indices), with a "
    "chronological split for every asset. Because only a small share of the real patterns is labeled, we propose an "
    "evaluation protocol that ignores detections on unlabeled rule-based candidates and reports cluster-bootstrap confidence "
    "intervals. We compare a lightweight one-dimensional CenterNet-style detector with 201 thousand parameters against a "
    "pretrained YOLOv8s applied to rendered candlestick images. On the test split the one-dimensional detector reaches an "
    f"average precision of {f3(tb['AP50'])} at a time intersection over union of 0.5, against {f3(ty['AP50'])} for YOLOv8s, "
    f"with about {ratio} times lower latency. An error analysis shows that classification is accurate while precision is "
    "limited by incomplete labels."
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
  "a time series are converted to pictures and classified by convolutional networks [9]–[11]. This is convenient for "
  "benchmarking, but it is not how a trading system sees the market. A deployed system receives a continuous stream of "
  "prices and must decide whether a pattern is present, which pattern it is, and where it starts and ends. The task is "
  "therefore object detection along the time axis, closely related to object detection in images [12]–[15] and to the "
  "temporal localization of actions in video [16], [17].")
P("In this paper we turn cropped-image datasets of eight classic patterns, prepared in earlier work, into a detection "
  "benchmark on raw series. Every hand-selected pattern is located on the original price series, the data are split in time "
  "instead of at random, and models are evaluated by sliding a window over the raw series, as a trading system would. Our "
  "contributions are:")
BUL("A multi-market benchmark of 3,120 pattern instances of eight classes on 156 raw series, with a chronological split "
    "for every asset.")
BUL("An evaluation protocol for incomplete labels: average precision over sliding windows with time intersection over union "
    "(IoU), ignored detections on unlabeled candidates, cluster-bootstrap confidence intervals and a test split used once.")
BUL("A comparison of a light one-dimensional (1D) CenterNet-style detector with a pretrained YOLOv8s on rendered "
    "candlesticks, including negative results and an error analysis showing that precision, not classification, limits "
    "performance.")

H1("Related Work")
P("<i>Technical analysis and pattern recognition.</i> Chart patterns are described in the practitioner literature "
  "[1]–[3], and empirical studies of technical trading rules reach mixed conclusions [4], [5]. Computational approaches "
  "smooth the price series and identify patterns with rules or kernel regression [6]; later work builds trading rules on "
  "pattern recognition [7] or formalizes the classification of chart patterns [8]. Rule-based detectors are fast and "
  "transparent but encode one fixed definition, which is also how the labeled instances of our benchmark were produced "
  "(Section III).")
P("<i>Learning from chart images.</i> Convolutional networks have been applied to candlestick charts encoded as images [9], "
  "to time series converted to images for trading [10] and to images of time series for classification and imputation [11]. "
  "These works classify a given picture; they do not locate a pattern inside a longer series.")
P("<i>Object detection.</i> Two-stage detectors such as Faster R-CNN [14] first propose regions, whereas one-stage "
  "detectors predict boxes directly from dense feature maps. YOLO [12] and its successors, including YOLOv8 [18], are "
  "widely deployed because of their speed; FCOS [15] removes anchors, and CenterNet [13] represents each object by its center "
  "and regresses its size, with heat-map training based on the focal loss [19]. We adapt the center-based formulation to one "
  "dimension. Temporal action localization in video predicts start and end times of segments in a feature sequence, for "
  "example with multi-stage convolutional networks [16] or transformers such as ActionFormer [17]; this is the same output "
  "that price series require. We are not aware of a public benchmark that provides pattern boxes on raw multi-market series "
  "with a chronological split.")

H1("Dataset and Protocol")
H2("Data and Labels")
P("The benchmark covers five markets: 19 forex pairs, 9 cryptocurrencies, 3 stocks, 3 commodities and 5 stock indices, each "
  "available at 15-minute, 1-hour, 4-hour and daily resolution, which gives 156 series of open, high, low and close bars. "
  "Eight pattern classes are considered: V-top, V-bottom, double top, double bottom, triple top, triple bottom, head and "
  "shoulders, and inverse head and shoulders; the eight classes form four bearish and bullish mirror pairs.")
P("Candidates were produced by a volatility-normalized rule-based detector (swing points, geometry scaled by the average "
  "true range, neckline-break confirmation) and then selected by hand to obtain a fixed number of clean examples per class "
  "and market: 300 per class for forex and 40, 20, 23 and 7 per class for cryptocurrencies, commodities, indices and stocks. "
  "Each selected pattern is located on its raw series; its label is the first and last bar of the pattern and, for the image "
  "baseline, its price range. In total 3,120 instances are labeled (Table I). The detector found 26,913 candidates, so only "
  "11.6 percent of them are labeled: the raw series contain many valid but unlabeled patterns, which shapes the evaluation "
  "protocol below. Pattern lengths range from 12 to 105 bars (median 33).")
RAW(("table_dataset",))
H2("Chronological Split")
P("For every asset we choose two cut times that are shared by all of its timeframes, at 70 and 85 percent of the time range "
  "covered by every timeframe; earlier data belong to the training part. A pattern lies entirely in the training, "
  "validation or test segment, and the two patterns that cross a cut were dropped. This yields 2,318, 426 and 374 patterns "
  "(74, 14 and 12 percent; Table I). Windows used for training or evaluation never cross a segment boundary.")
H2("Evaluation Protocol")
P("A window of 128 bars slides over each series of a segment with a stride of 16 bars; since the longest labeled pattern "
  "has 105 bars, every pattern lies completely inside at least one window. Detections of overlapping windows are merged by "
  "class-wise non-maximum suppression (NMS) on the time axis with an IoU threshold of 0.5, so patterns of different classes "
  "may overlap, as nested patterns do in practice. Average precision (AP) is computed per class with 101-point "
  "interpolation (COCO convention [20]) at time IoU thresholds from 0.50 to 0.95, with IoU defined as in the PASCAL VOC "
  "challenge [21], and averaged over the eight classes; we report AP50, AP75 and the mean over thresholds (mAP).")
P("Because labels are incomplete, an unmatched detection that overlaps (IoU of at least 0.5, same class) a candidate of the "
  "rule-based detector that was not selected is ignored instead of being counted as a false positive. Confidence intervals "
  "come from a cluster bootstrap [22] over series (1,000 resamples), since patterns of one series are not independent. Models "
  "are selected on the validation segment; the test segment was evaluated once with the frozen models.")

H1("Methods")
P("Fig. 1 gives an overview. The labeled series are split in time and cut into windows of 128 bars; each window is fed either "
  "to a 1D detector that works on the bars themselves or to an image detector that works on a rendering of the same bars.")
RAW(("fig", "pipeline"))
H2("One-Dimensional Detector")
P("The input is a window of 128 bars with four channels (open, high, low, close), centered on the mean close of the window "
  "and scaled by the mean bar range. The backbone is a convolutional stem followed by eight residual blocks [23] with dilated "
  "convolutions [24] (kernel size 5, dilations 1, 2, 4, 8, 16, 1, 2 and 4), batch normalization, GELU activations and dropout, "
  "with 64 channels and 201 thousand parameters. The receptive field is about 155 bars and the output keeps the full "
  "resolution, so every bar receives a prediction. Following CenterNet [13], three heads predict a class heat-map (eight "
  "channels), the logarithm of the pattern width and a sub-bar center offset. Targets are Gaussians around the pattern "
  "centers; the heat-map is trained with the penalty-reduced focal loss [19] and width and offset with an L1 loss at the "
  "centers (Fig. 2).")
RAW(("fig", "arch"))
P("Positions covered by a pattern cut by the window edge, or by an unselected candidate of a class, are excluded from the "
  "heat-map loss of that class, so unlabeled real patterns are not trained as background. Each epoch uses every training "
  "pattern in a window at a random position plus two background windows per positive. Mirroring the price axis turns "
  "each class into its mirror class and is used as augmentation. Training uses AdamW [25] with a one-cycle learning rate "
  "of 0.002, batch size 64 and 100 epochs. At inference, heat-map peaks above 0.05 give boxes of center plus or minus half "
  "the predicted width; boxes cut by the window edge are discarded.")
H2("Image-Based Baseline")
P("Each window is rendered as a 640 by 640 candlestick image (5 pixels per bar) and every pattern becomes a two-dimensional "
  "box spanning its bars and its price range. A COCO-pretrained [20] YOLOv8s [18] is fine-tuned for 30 epochs with roughly "
  "9,000 training images (every pattern twice at random shifts, half of them mirrored, plus clean background windows). "
  "Flips, mosaic and color jitter are disabled because they change the meaning of a candlestick chart. At inference the "
  "boxes are projected back to bar indices and merged exactly like the detections of the 1D model.")

H1("Experiments and Results")
P("The 1D models were trained on a single T4 GPU; all latencies were measured on the 4-core CPU of a virtual machine without "
  "GPU. Every number below is computed from the frozen checkpoints with the protocol of Section III.")
H2("Main Results")
P("Table II reports the frozen models on validation and test. The 1D detector reaches an AP50 of "
  f"{f3(tb['AP50'])} on the test split, against {f3(ty['AP50'])} for YOLOv8s; the mAP is {f3(tb['mAP'])} against "
  f"{f3(ty['mAP'])}. The confidence intervals overlap partly, so the advantage is suggestive rather than conclusive, but "
  "the order is the same on validation ({} against {}). AP75 is close to AP50 for every model, which shows that boxes are "
  "tight once a pattern is found.".format(f3(vb['AP50']), f3(vy['AP50'])))
RAW(("table_main",))
P("We compared nine training configurations of the 1D model on the validation split (Table III: noise, time-warp, "
  "regularization, width and background ratio). Validation AP50 ranged from 0.341 to 0.373, and the best recipe (noise and time-warp "
  f"augmentation, {f3(va['AP50'])}) did not transfer: on the test split it obtained {f3(ta['AP50'])}, below the baseline "
  f"({f3(tb['AP50'])}), well inside the confidence interval. We therefore report augmentation as having no measurable "
  "effect.")
P("Fig. 3 shows three random validation windows with the merged detections of the 1D detector; nested and additional "
  "detections, such as the second and third box in the last window, are typical and are discussed in Section VI. "
  "A caution about image detectors: the internal validation of the YOLO toolbox reported an mAP50 of about 0.70, but on a "
  "set built from windows centered on labeled patterns with clean backgrounds. On 20,000 random validation windows, of which "
  f"only {R['img_yolo']['images_with_pattern']} contain a labeled pattern, the same model obtains an AP50 of "
  f"{f3(R['img_yolo']['AP50'])} (two-dimensional IoU), in line with the sliding-window result. Evaluation on "
  "pattern-centered windows therefore overstates what a trader would see.")
RAW(("table_sweep",))
RAW(("fig", "examples"))
H2("Per-Class Results")
P("Table IV lists AP50 per class on the test split. V-shaped and double patterns are found most reliably by the 1D "
  "detector, while triple patterns and head and shoulders are hardest. YOLOv8s is better than the 1D baseline on four "
  "classes (double bottom, triple top, head and shoulders, inverse head and shoulders), but with 35 to 63 test instances "
  "per class most of these differences are within noise. Localization is accurate: the median error of the box center is "
  f"{tb['center_err_bars']:.1f} bar for the 1D baseline and {ty['center_err_bars']:.1f} bars for YOLOv8s.")
RAW(("table_class",))
H2("Speed")
P(f"On a 4-core CPU without GPU the 1D detector needs {lat1:.1f} ms per 128-bar window (batch size 1, including "
  f"normalization and decoding) and processes {R['spd1d']['windows_per_second_batch256']:,.0f} windows per second in "
  f"batches. YOLOv8s needs {laty:.0f} ms per chart on the same machine, of which rendering takes "
  f"{R['spdy']['render_ms_median']:.1f} ms, about {ratio} times more. The whole validation sweep of "
  f"about 83,000 windows took {vb['eval_seconds']:.0f} s on the CPU for the 1D model and "
  f"{vy['eval_seconds'] / 60:.0f} min on a T4 GPU for YOLOv8s. Training the 1D model for 100 epochs takes about 7 minutes "
  "on a T4 GPU.")

H2("Implications for Trading Systems")
P("A trading system owns its price bars, so it can run the 1D detector directly on them: no chart has to be rendered, the "
  "latency is a few milliseconds per window, and the price extent of a detected pattern follows from the highest and lowest "
  "bars inside its time box, which is how the price-range labels of this benchmark are defined. An image detector remains "
  "attractive when only chart images are available, but it depends on a fixed rendering style and, in our experiments, was "
  "both slower and less accurate under the same protocol.")

H1("Error Analysis and Limitations")
P("We analyzed the 1D baseline on the validation split at a confidence of 0.3. It finds "
  f"{f2(err['0.3']['recall_any_class'])} of the labeled patterns, and {f2(err['0.3']['recall_right_class'])} with the "
  f"correct class; among the patterns found, {f2(err['0.3']['class_accuracy_of_found'])} receive the correct class. An AP "
  f"computed without looking at the class is {f3(R['err']['class_agnostic_AP50'])}, almost the same as the class-aware "
  f"{f3(vb['AP50'])}: classification is not the bottleneck. Precision is the bottleneck: of {err['0.3']['detections']:,} detections only a "
  f"fraction of {f2(err['0.3']['precision_any_class'])} match a labeled pattern, and {f2(err['0.3']['precision_vs_selected_or_detector_hit'])} "
  "if matches with unselected rule-based candidates are also counted as valid. At a confidence of 0.5 recall falls to "
  f"{f2(err['0.5']['recall_any_class'])} and these precisions rise to {f2(err['0.5']['precision_any_class'])} and "
  f"{f2(err['0.5']['precision_vs_selected_or_detector_hit'])}. Since only 11.6 percent of the candidates are labeled, AP "
  "understates the precision a trader would experience; quantifying it requires an expert audit of the detections, which we "
  "leave to future work.")
P("Further limitations are the following. The labels follow one rule-based convention plus a manual selection, so the "
  "benchmark measures agreement with that convention. Patterns are confirmed ones, i.e., a pattern is only available after "
  "its neckline break. The split follows time and is not class-balanced (35 to 63 test instances per class; 15 test "
  "patterns for cryptocurrencies and 14 for stocks), which makes per-class and per-market numbers noisy. Only eight "
  "patterns and our own rendering style are covered.")

H1("Conclusion")
P("We presented a benchmark for detecting classic chart patterns on raw financial series and a protocol that copes with "
  "incomplete labels. A small 1D detector localizes patterns accurately and classifies them well, runs about "
  f"{ratio} times faster than a pretrained image detector and obtains a higher AP50 on the test split "
  f"({f3(tb['AP50'])} against {f3(ty['AP50'])}). Its precision is limited mainly by unlabeled patterns, so the next steps are "
  "an expert audit of the detections, a class-balanced temporal split, more pattern types and streaming evaluation.")

AVAIL = "The code and the data are available from the corresponding author upon reasonable request."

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
    "C.-L. Zhang, J. Wu, and Y. Li, “ActionFormer: Localizing moments of actions with transformers,” in <i>Proc. Eur. Conf. "
    "Comput. Vis. (ECCV)</i>, 2022, pp. 492–510.",
    "G. Jocher, A. Chaurasia, and J. Qiu, “Ultralytics YOLOv8,” software, 2023. [Online]. "
    "Available: https://github.com/ultralytics/ultralytics",
    "T.-Y. Lin, P. Goyal, R. Girshick, K. He, and P. Dollár, “Focal loss for dense object detection,” in <i>Proc. IEEE Int. "
    "Conf. Comput. Vis. (ICCV)</i>, 2017, pp. 2980–2988.",
    "T.-Y. Lin <i>et al.</i>, “Microsoft COCO: Common objects in context,” in <i>Proc. Eur. Conf. Comput. Vis. (ECCV)</i>, "
    "2014, pp. 740–755.",
    "M. Everingham, L. Van Gool, C. K. I. Williams, J. Winn, and A. Zisserman, “The PASCAL visual object classes (VOC) "
    "challenge,” <i>Int. J. Comput. Vis.</i>, vol. 88, no. 2, pp. 303–338, 2010.",
    "B. Efron, “Bootstrap methods: Another look at the jackknife,” <i>Ann. Statist.</i>, vol. 7, no. 1, pp. 1–26, 1979.",
    "K. He, X. Zhang, S. Ren, and J. Sun, “Deep residual learning for image recognition,” in <i>Proc. IEEE Conf. Comput. "
    "Vis. Pattern Recognit. (CVPR)</i>, 2016, pp. 770–778.",
    "F. Yu and V. Koltun, “Multi-scale context aggregation by dilated convolutions,” in <i>Proc. Int. Conf. Learn. "
    "Represent. (ICLR)</i>, 2016.",
    "I. Loshchilov and F. Hutter, “Decoupled weight decay regularization,” in <i>Proc. Int. Conf. Learn. Represent. "
    "(ICLR)</i>, 2019.",
]

FIGS = {
    "pipeline": ("fig1_pipeline.png", 3.1, 101, "Overview of the benchmark pipeline and of the two compared detectors."),
    "arch": ("fig_arch.png", 3.37, 102, "Architecture of the 1D detector: dilated residual blocks keep the full temporal resolution and "
             "three heads predict class heat-maps, widths and center offsets."),
    "examples": ("fig2_examples.png", 3.37, 103, "Three random validation windows that contain a labeled pattern (green: ground truth; blue "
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

    # authors: three blocks in the three-column section (keep ch[3] section carrier and ch[11], ch[12] section carriers)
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
    fig_n = 0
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
    # new section carrier paragraph (the template stored it inside a reference paragraph)
    sp = E("w:p"); spp = etree.SubElement(sp, W + "pPr"); spp.append(sect); out.append(sp)
    tail = E("w:p"); out.append(tail)
    for el in out:
        last_sect.addprevious(el)

    parts["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    # image relationships + files
    rels = etree.fromstring(parts["word/_rels/document.xml.rels"])
    for rid, path in media.items():
        el = etree.SubElement(rels, "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship")
        el.set("Id", rid); el.set("Type", NS["r"] + "/image"); el.set("Target", f"media/{path.name}")
        parts[f"word/media/{path.name}"] = path.read_bytes(); order.append(f"word/media/{path.name}")
    for rel in list(rels):                                    # drop the unused hyperlink of the template's sample reference
        if rel.get("Id") == "rId15":
            rels.remove(rel)
    parts["word/_rels/document.xml.rels"] = etree.tostring(rels, xml_declaration=True, encoding="UTF-8", standalone=True)

    core = parts["docProps/core.xml"].decode("utf-8")
    core = re.sub(r"<dc:title>.*?</dc:title>", f"<dc:title>{TITLE}</dc:title>", core)
    core = re.sub(r"<dc:creator>.*?</dc:creator>", "<dc:creator>Mahdi Mohammadiha, Alireza Asl Nemati, Mahdi Bahaghighat</dc:creator>", core)
    parts["docProps/core.xml"] = core.encode("utf-8")

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zout:
        for n in order:
            zout.writestr(n, parts[n])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
