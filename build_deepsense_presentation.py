# -*- coding: utf-8 -*-
"""Build the DeepSense BRAC project presentation (16:9, image-based slides + PPTX).

Source of truth: q1_final_pdf.txt (official fixed Scenario 23 partitions),
figures/ (official result figures), paper tables.  A later stratified re-run is
mentioned only as a clearly-labelled consistency check.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pptx import Presentation
from pptx.util import Inches

# ----------------------------------------------------------------------------
# Paths / constants
# ----------------------------------------------------------------------------
ROOT = Path(r"E:\DeepsenseBracu\DeepSense__BRAC")
ASSETS = ROOT / "presentation_ds_assets"
CHARTS = ASSETS / "charts"
SLIDES = ASSETS / "slides"
for folder in (ASSETS, CHARTS, SLIDES):
    folder.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
TOTAL = 16

NAVY = "#071A2F"
NAVY2 = "#0E2A47"
NAVY3 = "#183B5C"
TEAL = "#0E9AA7"
TEAL_LIGHT = "#5CC8CF"
CYAN = "#7FDBE1"
MAGENTA = "#B0175A"
PINK = "#E05A93"
GOLD = "#D99A2B"
GOLD_LIGHT = "#F6D28B"
GREEN = "#2A8C6A"
RED = "#B93A32"
INK = "#142033"
MUTED = "#5C6B7F"
FAINT = "#8C99A8"
PALE = "#F2F6F9"
PALE_BLUE = "#EAF2F8"
PALE_GREEN = "#E8F4EE"
PALE_PURPLE = "#F0EAF7"
PALE_GOLD = "#FEF4DF"
PALE_RED = "#FBECEA"
BORDER = "#D8E1E8"
WHITE = "#FFFFFF"

FONT_DIR = Path(r"C:\Windows\Fonts")
_FONT_MAP = {
    ("regular", False): "segoeui.ttf",
    ("semibold", False): "seguisb.ttf",
    ("bold", False): "segoeuib.ttf",
    ("light", False): "segoeuil.ttf",
    ("regular", True): "segoeuii.ttf",
    ("semibold", True): "seguisbi.ttf",
    ("bold", True): "segoeuibi.ttf",
}
_font_cache: dict[tuple[int, str, bool], ImageFont.FreeTypeFont] = {}


def font(size: int, weight: str = "regular", italic: bool = False) -> ImageFont.FreeTypeFont:
    key = (size, weight, italic)
    if key not in _font_cache:
        name = _FONT_MAP.get((weight, italic), "segoeui.ttf")
        _font_cache[key] = ImageFont.truetype(str(FONT_DIR / name), size)
    return _font_cache[key]


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont,
         max_width: int) -> list[str]:
    lines: list[str] = []
    for para in str(text).split("\n"):
        if not para:
            lines.append("")
            continue
        words = para.split(" ")
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if draw.textlength(trial, font=fnt) <= max_width:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


def text_block(draw: ImageDraw.ImageDraw, box, text, size=30, color=INK,
               weight="regular", line=1.22, align="left", valign="top",
               italic=False) -> float:
    x1, y1, x2, y2 = box
    fnt = font(size, weight, italic)
    lines = wrap(draw, text, fnt, max(10, x2 - x1))
    lh = int(size * line)
    total = len(lines) * lh
    y = y1 if valign == "top" else y1 + (y2 - y1 - total) / 2
    for ln in lines:
        tw = draw.textlength(ln, font=fnt)
        x = x1 if align == "left" else (x2 - tw if align == "right" else x1 + (x2 - x1 - tw) / 2)
        draw.text((x, y), ln, font=fnt, fill=color)
        y += lh
    return y


def bullets(draw: ImageDraw.ImageDraw, box, items, size=28, color=INK,
            bullet_color=TEAL, gap=18, bullet="•", line=1.2) -> float:
    x1, y1, x2, y2 = box
    y = y1
    for item in items:
        fnt = font(size)
        lines = wrap(draw, item, fnt, max(10, x2 - x1 - 42))
        draw.text((x1, y - 2), bullet, font=font(size, "bold"), fill=bullet_color)
        for ln in lines:
            draw.text((x1 + 36, y), ln, font=fnt, fill=color)
            y += int(size * line)
        y += gap
    return y


def pill(draw: ImageDraw.ImageDraw, box, text, size=20, fill=NAVY, color=WHITE,
         outline=None, weight="semibold") -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=int((y2 - y1) / 2), fill=fill, outline=outline, width=2)
    fnt = font(size, weight)
    bb = draw.textbbox((0, 0), text, font=fnt)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.text((x1 + (x2 - x1 - tw) / 2, y1 + (y2 - y1 - th) / 2 - bb[1]), text, font=fnt, fill=color)


def arrow(draw: ImageDraw.ImageDraw, p1, p2, color=NAVY2, width=4, head=13) -> None:
    draw.line([tuple(p1), tuple(p2)], fill=color, width=width)
    ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    for delta in (2.55, -2.55):
        draw.line([tuple(p2), (p2[0] + head * math.cos(ang + delta),
                              p2[1] + head * math.sin(ang + delta))], fill=color, width=width)


def rounded(draw: ImageDraw.ImageDraw, box, radius=18, fill=WHITE, outline=None, width=2):
    draw.rounded_rectangle(tuple(box), radius=radius, fill=fill, outline=outline, width=width)


def paste_cover(canvas: Image.Image, path: Path, box, radius=0):
    x1, y1, x2, y2 = map(int, box)
    img = Image.open(path).convert("RGB")
    bw, bh = x2 - x1, y2 - y1
    ratio = max(bw / img.width, bh / img.height)
    img = img.resize((max(1, int(img.width * ratio)), max(1, int(img.height * ratio))),
                     Image.Resampling.LANCZOS)
    left = max(0, (img.width - bw) // 2)
    top = max(0, (img.height - bh) // 2)
    img = img.crop((left, top, left + bw, top + bh))
    if radius:
        mask = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw, bh), radius=radius, fill=255)
        canvas.paste(img, (x1, y1), mask)
    else:
        canvas.paste(img, (x1, y1))
    return img


def paste_contain(canvas: Image.Image, path: Path, box, radius=0, sharpen=True):
    x1, y1, x2, y2 = map(int, box)
    img = Image.open(path).convert("RGB")
    bw, bh = x2 - x1, y2 - y1
    ratio = min(bw / img.width, bh / img.height)
    nw, nh = max(1, int(img.width * ratio)), max(1, int(img.height * ratio))
    img = img.resize((nw, nh), Image.Resampling.LANCZOS)
    if sharpen:
        img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=80, threshold=2))
    px, py = x1 + (bw - nw) // 2, y1 + (bh - nh) // 2
    if radius:
        mask = Image.new("L", (nw, nh), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, nw, nh), radius=radius, fill=255)
        canvas.paste(img, (px, py), mask)
    else:
        canvas.paste(img, (px, py))
    return img


def circle_crop(path: Path, center, radius: int, out_size: int) -> Image.Image:
    img = Image.open(path).convert("RGB")
    box = (center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius)
    crop = img.crop(box).resize((out_size, out_size), Image.Resampling.LANCZOS)
    crop = crop.filter(ImageFilter.UnsharpMask(radius=1.6, percent=140, threshold=2))
    mask = Image.new("L", (out_size, out_size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, out_size, out_size), fill=255)
    return crop, mask


def header(kicker: str, title: str, num: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 9), fill=NAVY)
    d.rectangle((0, 9, 265, 12), fill=TEAL)
    d.rectangle((265, 9, 345, 12), fill=MAGENTA)
    d.text((90, 42), kicker.upper(), font=font(21, "semibold"), fill=TEAL)
    d.text((90, 80), title, font=font(44, "semibold"), fill=NAVY)
    d.text((W - 90, 46), f"{num:02d} / {TOTAL:02d}", font=font(20, "semibold"),
           fill=FAINT, anchor="ra")
    d.line((90, 1009, W - 90, 1009), fill=BORDER, width=1)
    d.text((90, 1024), "DeepSense BRAC  ·  DeepSense 6G Scenario 23  ·  Multimodal beam prediction",
           font=font(18), fill=FAINT)
    d.text((W - 90, 1024), "24 November 2026", font=font(18), fill=FAINT, anchor="ra")
    return im, d


def save(im: Image.Image, idx: int) -> Path:
    path = SLIDES / f"slide_{idx:02d}.png"
    im.save(path, quality=96)
    return path


# ----------------------------------------------------------------------------
# Matplotlib helpers and charts
# ----------------------------------------------------------------------------
plt.rcParams.update({
    "font.family": "Segoe UI",
    "font.size": 15,
    "axes.edgecolor": "#8C99A8",
    "axes.labelcolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "text.color": INK,
    "figure.dpi": 220,
    "savefig.dpi": 220,
})


def _clean_axes(ax, grid_axis="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis=grid_axis, color="#DDE5EC", linewidth=1.1)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def make_ablation_chart():
    # Official fixed-partition values (Table II of the paper).
    models = ["Proxy only", "Image only", "Image + proxy", "Full fusion"]
    top1 = [60.32, 85.43, 86.57, 86.39]
    colors = ["#9AA8B7", "#2E6DA4", TEAL, GOLD]
    fig, ax = plt.subplots(figsize=(8.2, 4.5))
    y = np.arange(len(models))
    bars = ax.barh(y, top1, color=colors, height=0.56)
    for bar, val in zip(bars, top1):
        ax.text(val + 1.0, bar.get_y() + bar.get_height() / 2, f"{val:.2f}%",
                va="center", ha="left", fontsize=17, fontweight="semibold", color=INK)
    ax.set_yticks(y, models, fontsize=16)
    ax.invert_yaxis()
    ax.set_xlim(0, 103)
    ax.set_xlabel("Top-1 accuracy (%)", fontsize=15)
    _clean_axes(ax, "x")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout(pad=0.4)
    out = CHARTS / "ablation_top1.png"
    fig.savefig(out, transparent=True, bbox_inches="tight")
    plt.close(fig)
    return out


def make_coverage_chart():
    k = np.array([1, 3, 5])
    series = {
        "Proxy only": ([60.32, 91.04, 97.72], "#9AA8B7", "o", 2.4, "-"),
        "Image only": ([85.43, 99.56, 99.82], "#2E6DA4", "o", 2.8, "-"),
        "Image + proxy": ([86.57, 99.65, 99.91], TEAL, "D", 4.0, "-"),
        "Full fusion": ([86.39, 99.30, 99.82], GOLD, "s", 2.4, "--"),
    }
    fig, ax = plt.subplots(figsize=(7.8, 5.0))
    for name, (vals, color, marker, lw, ls) in series.items():
        ax.plot(k, vals, marker=marker, color=color, linewidth=lw, linestyle=ls,
                markersize=9 if name == "Image + proxy" else 7, label=name,
                zorder=4 if name == "Image + proxy" else 3)
        if name == "Image + proxy":
            for kk, vv in zip(k, vals):
                ax.annotate(f"{vv:.2f}", (kk, vv), textcoords="offset points", xytext=(0, 9),
                            ha="center", va="bottom", fontsize=12, color=color,
                            fontweight="semibold",
                            path_effects=[pe.withStroke(linewidth=3, foreground="white")])
    ax.set_xticks([1, 3, 5])
    ax.set_xlim(0.8, 5.45)
    ax.set_ylim(55, 103.5)
    ax.set_xlabel("Retained beam candidates, k", fontsize=14)
    ax.set_ylabel("Correct beam in shortlist (%)", fontsize=14)
    ax.legend(loc="lower right", frameon=False, fontsize=12.5)
    _clean_axes(ax, "y")
    fig.tight_layout(pad=0.4)
    out = CHARTS / "coverage.png"
    fig.savefig(out, transparent=True, bbox_inches="tight")
    plt.close(fig)
    return out


def make_heatmap():
    # Official fixed-partition stress table (Table III).
    rows = ["Clean", "Black image", "25% brightness", "Zeroed proxy",
            "NLOS-like", "Proxy noise"]
    cols = ["Proxy", "Image", "Image + proxy"]
    data = np.array([
        [60.32, 85.43, 86.57],
        [60.32, 23.18, 44.60],
        [60.32, 25.37, 54.08],
        [4.83, 85.43, 8.52],
        [31.43, 85.43, 84.11],
        [17.56, 85.43, 64.53],
    ])
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
        "ds", ["#FFF7D6", "#EFD79B", "#9CCBC8", "#3F8FAE", "#1E4F7A", "#0B2E4F"])
    fig, ax = plt.subplots(figsize=(9.4, 5.4))
    im = ax.imshow(data, cmap=cmap, aspect="auto", vmin=0, vmax=100)
    ax.set_xticks(np.arange(len(cols)), cols, fontsize=15)
    ax.set_yticks(np.arange(len(rows)), rows, fontsize=15)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_color("#9FB0BE")
        spine.set_linewidth(1.0)
    for i in range(len(rows)):
        for j in range(len(cols)):
            val = data[i, j]
            color = "white" if val >= 55 else INK
            ax.text(j, i, f"{val:.1f}", ha="center", va="center", fontsize=15,
                    color=color, fontweight="semibold")
    # Emphasise the zeroed-proxy collapse.
    ax.add_patch(matplotlib.patches.Rectangle((1.5, 2.5), 1, 1, fill=False,
                                              edgecolor="#C0392B", linewidth=3.5))
    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cbar.set_label("Top-1 accuracy (%)", fontsize=13)
    cbar.ax.tick_params(labelsize=11, length=0)
    cbar.outline.set_visible(False)
    fig.tight_layout(pad=0.4)
    out = CHARTS / "stress_heatmap.png"
    fig.savefig(out, transparent=True, bbox_inches="tight")
    plt.close(fig)
    return out


def make_drift_chart():
    features = ["Speed", "Δx", "Δy", "sin(heading)", "heading", "x·y"]
    psi = [0.4727, 0.3082, 0.2494, 0.0244, 0.0173, 0.0156]
    colors = [RED if v >= 0.25 else (GOLD if v >= 0.10 else GREEN) for v in psi]
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    y = np.arange(len(features))
    bars = ax.barh(y, psi, color=colors, height=0.58)
    for bar, val in zip(bars, psi):
        ax.text(val + 0.008, bar.get_y() + bar.get_height() / 2, f"{val:.3f}",
                va="center", ha="left", fontsize=13, color=INK, fontweight="semibold")
    ax.axvline(0.10, color=GOLD, linestyle="--", linewidth=1.4)
    ax.axvline(0.25, color=RED, linestyle="--", linewidth=1.4)
    ax.text(0.101, 5.55, "moderate", fontsize=11, color=GOLD, ha="left")
    ax.text(0.252, 5.55, "high", fontsize=11, color=RED, ha="left")
    ax.set_yticks(y, features, fontsize=14)
    ax.invert_yaxis()
    ax.set_xlim(0, 0.55)
    ax.set_xlabel("Population Stability Index (PSI)", fontsize=13)
    _clean_axes(ax, "x")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout(pad=0.4)
    out = CHARTS / "drift_psi.png"
    fig.savefig(out, transparent=True, bbox_inches="tight")
    plt.close(fig)
    return out


def make_shapley_chart():
    labels = ["Chance", "Image", "Proxy", "Joint"]
    bottoms = [0, 3.12, 57.40, 0]
    heights = [3.12, 54.28, 29.17, 86.57]
    colors = ["#C9D2DB", "#2E6DA4", GOLD, GREEN]
    fig, ax = plt.subplots(figsize=(7.6, 4.9))
    x = np.arange(len(labels))
    bars = ax.bar(x, heights, bottom=bottoms, color=colors, width=0.62)
    for i, (b, h) in enumerate(zip(bottoms, heights)):
        if i == 0:
            text = f"{h:.2f}"
        elif i == 3:
            text = f"{h:.2f}"
        else:
            text = f"+{h:.2f}"
        ax.text(i, b + h + 2.0, text, ha="center", va="bottom",
                fontsize=15, fontweight="semibold", color=INK)
    # connector lines for the waterfall
    for i in range(len(labels) - 1):
        top = bottoms[i] + heights[i]
        ax.plot([i + 0.31, i + 0.69], [top, top], color="#7C8A99", linewidth=1.3, linestyle=":")
    ax.set_xticks(x, labels, fontsize=15)
    ax.set_ylim(0, 102)
    ax.set_ylabel("Top-1 accuracy (%)", fontsize=13)
    _clean_axes(ax, "y")
    fig.tight_layout(pad=0.4)
    out = CHARTS / "shapley.png"
    fig.savefig(out, transparent=True, bbox_inches="tight")
    plt.close(fig)
    return out


print("Building charts ...")
CHART_ABLATION = make_ablation_chart()
CHART_COVERAGE = make_coverage_chart()
CHART_HEATMAP = make_heatmap()
CHART_DRIFT = make_drift_chart()
CHART_SHAPLEY = make_shapley_chart()

# ----------------------------------------------------------------------------
# Notes
# ----------------------------------------------------------------------------
NOTES = {
1: """Welcome. In the next 15 minutes I will show how we predict the serving mmWave beam for a real UAV link using only an RGB camera and the GPS position the drone already carries. The headline is 86.57% Top-1 and 99.91% Top-5 on the fixed DeepSense Scenario 23 test partition. I will also be explicit about what the evidence does not prove.""",
2: """Start with the cost. A 32-beam codebook gives the link gain it needs, but every candidate beam must be measured. That sweep costs latency, airtime and energy. The camera and GPS are already on the platform, so the question is whether they can replace most of the sweep. The photo shows the difficulty: the drone is a tiny object against the sky.""",
3: """Prior work gives us three reference points. Position-only is cheap but coarse; vision-only is rich but brittle; LiDAR, radar and measured CSI are powerful but add hardware, calibration and power. Our bet is the lightest useful combination: RGB plus existing GPS, with a deterministic position lifting we call proxy CSI. It is not measured CSI.""",
4: """Scenario 23 is a real 60 GHz UAV link. A stationary unit has a camera and a 16-element phased array; the drone carries a quasi-omni transmitter, GPS and inertial sensors. We retain every alternate entry of the 64-beam power sweep to get 32 candidates, then label each sample by the measured-power argmax. The fixed partitions are 6,832 train, 3,416 validation and 1,139 test; 29 of the 32 beams appear. The position map shows why position helps but is not a deterministic label.""",
5: """Four contributions. One, an aligned image-position pipeline with leak-free normalization. Two, a staged EfficientNet-B3 fusion network. Three, an explicitly defined proxy-channel lifting. Four, an evidence audit: Top-k ablation, PSI/KS drift, six stress conditions and group Shapley. The last one matters as much as the accuracy.""",
6: """Here is the architecture. Three branches: EfficientNet-B3 gives a 1,536-dimensional image feature; the 11-dimensional proxy goes through a 256-unit MLP; the 15-dimensional geometry goes through a 96-unit MLP. Fusion happens in two stages. First image plus proxy, producing a 256-dimensional joint feature. Then geometry is added through a final 352-to-768-to-384-to-32 classifier. The image and proxy encoders are frozen before the geometry stage, so the small branch cannot destabilize what already works.""",
7: """The proxy is the conceptual contribution. From x and y we build range, angle, sine and cosine, a phase-like term, an attenuation-like term, log distance, and in-phase/quadrature components. This gives a shallow MLP a coordinate system in which distance and direction are explicit. The warning is important: this is a deterministic feature lifting, not a channel estimate. There is no CSI measurement and no extra sensor at inference.""",
8: """The geometry branch adds motion: deltas, speed, heading and nonlinear terms. But motion is exactly where the fixed split shifts. Speed has PSI 0.473, delta-x 0.308, delta-y 0.249; heading and position interactions are low. The beam-label marginal is stable, with JS divergence 0.0081. So the shift is in motion, not in which beams appear. That is the first hint that extra geometry may not help.""",
9: """Training is deliberately staged. Image-only for 20 epochs, proxy-only for 100, image-plus-proxy fusion for 20, then geometry and the final head for 32. Each stage freezes what it should not disturb. Batch size is 16, seed is 42, normalization is fitted on the fitting partition only. The controller and early stopping see validation; the reported numbers are best-observed on the fixed test partition, which I will flag as a limitation.""",
10: """This is the main result. Proxy alone reaches 60.32% Top-1, so position is genuinely informative. Image alone reaches 85.43%, so vision is the dominant modality. Adding the proxy gives 86.57% Top-1, 99.65% Top-3 and 99.91% Top-5. That is +1.14 points at Top-1. Adding the explicit geometry branch gives 86.39%, 0.18 points lower, so it does not help on this split. The Top-3 and Top-5 numbers are the operationally important ones: the correct beam is missing from a three-candidate shortlist only four times in 1,139 samples, and from a five-candidate shortlist once.""",
11: """This slide turns accuracy into system cost. With image plus proxy, a three-beam refinement sweep contains the true beam 99.65% of the time; a five-beam sweep 99.91%. That is roughly a ten-fold reduction in measurements relative to sweeping all 32 beams, with a bounded residual risk. The grid is illustrative; the actual shortlist changes per sample.""",
12: """Stress tests show the two modalities fail differently. If the camera goes black, image-only falls to 23.18%, but fusion retains 44.60%; the proxy is a useful fallback. If the proxy is zeroed, fusion collapses to 8.52% even though image-only is still 85.43%. That is co-adaptation: the fusion head learned to rely on the proxy geometry. A synthetic NLOS-like perturbation costs only 2.46 points because the image still carries the decision. The fix is modality dropout, presence indicators and reliability-aware gating, not more capacity.""",
13: """Group Shapley confirms both modalities contribute: image +54.28 points, proxy +29.17, joint 86.57. But the conditioned attributions expose the same co-adaptation. Under a black image, proxy attribution rises to +39.3 points. Under a zeroed proxy, image attribution rises to +43.0 points, yet the joint model still collapses. The model does not have a learned fallback policy; it has a brittle joint interface.""",
14: """Four boundaries. First, one scenario, one fixed split, one seed; we have not measured cross-site, cross-weather or repeated-seed generalization. Second, checkpoints were retained while monitoring the official test partition, so the numbers are best-observed and may be optimistic; a definitive study needs validation-only selection. Third, the stress conditions are synthetic diagnostics, not measured failures. Fourth, no edge latency, memory or energy numbers. The claim is a strong fixed-split result and an honest reliability audit, not deployment readiness.""",
15: """To conclude: camera plus proxy CSI reaches 86.57% Top-1 and 99.91% Top-5 on the fixed split. The proxy adds 1.14 points over image-only; extra geometry does not help here. The main risks are motion drift and missing-modality brittleness. The next steps are validation-only selection, multi-seed and cross-scenario tests, modality dropout with uncertainty-aware gating, temporal tracking, and edge measurements. Thank you; I am happy to take questions.""",
16: """Backup slide, not part of the main talk. It contains the full official result table, the later stratified re-run with its split caveat, protocol notes and the key references. Use it for questions about exact numbers or comparability.""",
}


# ----------------------------------------------------------------------------
# Slide 1 - title
# ----------------------------------------------------------------------------
def slide_title():
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    # vertical gradient
    for yy in range(H):
        t = yy / H
        c = tuple(int(a * (1 - t) + b * t) for a, b in zip((5, 20, 38), (14, 42, 71)))
        d.line((0, yy, W, yy), fill=c)
    # decorative arcs / shards
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.polygon([(1320, 0), (1920, 0), (1920, 190), (1500, 60)], fill=(14, 154, 167, 38))
    od.polygon([(1600, 1080), (1920, 760), (1920, 1080)], fill=(176, 23, 90, 45))
    od.arc((1450, 520, 2150, 1220), 180, 330, fill=(92, 200, 207, 80), width=3)
    od.arc((1510, 580, 2090, 1160), 180, 330, fill=(92, 200, 207, 55), width=2)
    im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    d = ImageDraw.Draw(im)

    # left content
    d.text((100, 118), "DEEPSENSE BRAC  ·  PROJECT REVIEW", font=font(22, "semibold"), fill=CYAN)
    d.text((100, 178), "Seeing the Right Beam", font=font(66, "semibold"), fill=WHITE)
    d.text((100, 252), "Before the Sweep", font=font(66, "semibold"), fill=WHITE)
    text_block(d, (104, 360, 1100, 470),
               "Camera + geometry-derived proxy CSI for 32-beam prediction in DeepSense 6G Scenario 23",
               29, "#C9D8E8", line=1.25)
    d.rectangle((104, 505, 300, 511), fill=TEAL)
    d.rectangle((300, 505, 380, 511), fill=MAGENTA)
    d.text((104, 548), "24 November 2026", font=font(24, "semibold"), fill=WHITE)
    d.text((390, 548), "DeepSense BRAC", font=font(24), fill="#C9D8E8")
    text_block(d, (104, 600, 1080, 650),
               "Based on: Efficient Multimodal Beam Prediction for Real-World 6G UAV Communications",
               19, "#93A8BE", italic=True)

    chips = [("32 beams", 160), ("1,139 test samples", 210), ("86.57% Top-1", 200), ("99.91% Top-5", 190)]
    x = 104
    for label, width in chips:
        pill(d, (x, 700, x + width, 754), label, 20, fill="#123351", color=WHITE,
             outline="#2A5578")
        x += width + 14

    text_block(d, (104, 815, 1080, 900),
               "The question: can a camera and the GPS the drone already carries replace most of a 32-beam sweep?",
               25, "#DCE7F2", line=1.3)

    # right photo card
    card_box = (1130, 105, 1835, 960)
    rounded(d, card_box, 28, fill="#0B2440", outline="#294B6B", width=2)
    d.text((1170, 140), "SCENARIO 23  ·  CAMERA VIEW", font=font(19, "semibold"), fill=CYAN)

    photo_path = ROOT / "image_BS1_8847_17_52_59.jpg"
    photo_box = (1165, 180, 1800, 620)
    paste_cover(im, photo_path, photo_box, radius=18)
    d = ImageDraw.Draw(im)
    # beam cone from lower-left of photo to the drone
    beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    bd.polygon([(1180, 610), (1608, 420), (1660, 470)], fill=(92, 200, 207, 42))
    bd.line([(1180, 610), (1608, 420)], fill=(127, 219, 225, 170), width=2)
    bd.line([(1180, 610), (1660, 470)], fill=(127, 219, 225, 170), width=2)
    for r in (80, 160, 240):
        bd.arc((1608 - r, 420 - r, 1608 + r, 420 + r), 300, 360,
               fill=(127, 219, 225, 90), width=2)
    im = Image.alpha_composite(im.convert("RGBA"), beam).convert("RGB")
    d = ImageDraw.Draw(im)
    pill(d, (1185, 196, 1350, 238), "SAMPLE FRAME", 16, fill="#071A2F", color=WHITE,
         outline="#5CC8CF")

    # zoom circle
    zoom, mask = circle_crop(photo_path, (706, 390), 82, 210)
    im.paste(zoom, (1170, 650), mask)
    d = ImageDraw.Draw(im)
    d.ellipse((1170, 650, 1380, 860), outline="#5CC8CF", width=3)
    d.text((1405, 676), "The target is only", font=font(20), fill="#C9D8E8")
    d.text((1405, 706), "a few dozen pixels", font=font(20), fill="#C9D8E8")
    d.text((1405, 736), "wide.", font=font(20), fill="#C9D8E8")
    d.text((1405, 792), "Geometry still matters.", font=font(21, "semibold"), fill=WHITE)

    d.line((1168, 900, 1800, 900), fill="#294B6B", width=1)
    d.text((1168, 918), "A single RGB frame from the fixed receiver.", font=font(17), fill="#93A8BE")
    d.text((1800, 918), "DeepSense 6G", font=font(17, "semibold"), fill="#93A8BE", anchor="ra")
    return save(im, 1)


# ----------------------------------------------------------------------------
# Slide 2 - motivation
# ----------------------------------------------------------------------------
def slide_motivation():
    im, d = header("01 · MOTIVATION", "A 32-beam sweep is reliable — and expensive.", 2)

    # stat cards
    stats = [
        ("60 GHz", "mmWave carrier", TEAL),
        ("32", "candidate beams", GOLD),
        ("16", "array elements", MAGENTA),
    ]
    x = 90
    for value, label, accent in stats:
        rounded(d, (x, 180, x + 250, 320), 18, fill=PALE, outline=BORDER, width=1)
        d.rectangle((x, 180, x + 250, 186), fill=accent)
        d.text((x + 24, 205), value, font=font(48, "semibold"), fill=NAVY)
        d.text((x + 24, 272), label, font=font(21), fill=MUTED)
        x += 270

    text_block(d, (90, 365, 870, 430),
               "Every candidate beam must be probed before the link can carry payload.",
               30, NAVY, weight="semibold", line=1.25)
    bullets(d, (90, 460, 840, 760), [
        "Exhaustive sweeping spends latency, airtime and energy on measurements.",
        "Narrow beams buy gain, but small pointing errors cost the link.",
        "A camera and a GPS receiver are already on the platform.",
        "Can side information predict the serving beam before the sweep?",
    ], 27, gap=14)
    rounded(d, (90, 805, 870, 905), 18, fill=NAVY, outline=None)
    text_block(d, (120, 822, 840, 890),
               "Goal: turn a 32-beam search into a short, learned candidate set.",
               26, WHITE, weight="semibold", valign="center")

    # right: photo card with annotations
    photo_path = ROOT / "image_BS1_8847_17_52_59.jpg"
    rounded(d, (960, 180, 1830, 900), 24, fill="#0B2440", outline=BORDER, width=1)
    paste_cover(im, photo_path, (985, 205, 1805, 720), radius=14)
    d = ImageDraw.Draw(im)
    # labels
    d.line((1500, 430, 1613, 556), fill=TEAL_LIGHT, width=3)
    d.ellipse((1592, 556, 1634, 598), outline=TEAL_LIGHT, width=3)
    pill(d, (1380, 372, 1600, 418), "the drone", 19, fill=TEAL, color=NAVY)
    d.line((1120, 620, 1240, 620), fill=WHITE, width=2)
    d.text((1125, 580), "sky + clutter", font=font(20), fill=WHITE)
    d.text((1010, 745), "A real camera frame: the target is tiny, the background is not.",
           font=font(20), fill="#C9D8E8")
    # tiny inset
    zoom, mask = circle_crop(photo_path, (706, 390), 70, 180)
    im.paste(zoom, (1610, 700), mask)
    d = ImageDraw.Draw(im)
    d.ellipse((1610, 700, 1790, 880), outline=TEAL_LIGHT, width=3)
    d.text((1010, 820), "The classifier must infer direction from a few pixels and a GPS coordinate.",
           font=font(18), fill="#93A8BE")
    return save(im, 2)


# ----------------------------------------------------------------------------
# Slide 3 - design space
# ----------------------------------------------------------------------------
def slide_design_space():
    im, d = header("02 · DESIGN SPACE", "The design space: lighter than LiDAR, richer than GPS.", 3)
    text_block(d, (90, 168, 1800, 220),
               "Each modality buys information with a different hardware and robustness cost.",
               26, MUTED)

    cards = [
        ("POSITION ONLY", "GPS is everywhere", [
            "Cheap, low power, already deployed.",
            "Coarse: localization error becomes an adjacent-beam error.",
            "No explicit blockage or scene context.",
        ], TEAL, "Morais et al., ICC 2023"),
        ("VISION ONLY", "The scene is rich", [
            "Captures blockage, geometry and context.",
            "Brittle to lighting, weather, motion blur.",
            "The UAV may occupy very few pixels.",
        ], "#2E6DA4", "Jiang & Alkhateeb, 2022; Charan & Alkhateeb, 2025"),
        ("ACTIVE SENSING", "More physics, more cost", [
            "LiDAR, radar or measured CSI give explicit geometry.",
            "Extra hardware, calibration, processing and power.",
            "Often unavailable on a small aerial platform.",
        ], MAGENTA, "Jiang et al., 2023; Demirhan & Alkhateeb, 2022"),
    ]
    x = 90
    for kicker, title, items, accent, ref in cards:
        box = (x, 250, x + 550, 730)
        rounded(d, box, 20, fill=WHITE, outline=BORDER, width=1)
        d.rectangle((x, 250, x + 550, 258), fill=accent)
        d.text((x + 28, 288), kicker, font=font(19, "semibold"), fill=accent)
        d.text((x + 28, 320), title, font=font(29, "semibold"), fill=NAVY)
        bullets(d, (x + 28, 385, x + 520, 650), items, 22, gap=12, bullet_color=accent)
        d.text((x + 28, 692), ref, font=font(17, italic=True), fill=FAINT)
        x += 590

    rounded(d, (90, 780, 1830, 930), 20, fill=PALE_BLUE, outline="#B9D3E4", width=2)
    d.text((120, 806), "THIS WORK", font=font(20, "semibold"), fill=TEAL)
    text_block(d, (300, 800, 1800, 910),
               "RGB + existing GPS  →  deterministic proxy CSI  →  staged fusion.\n"
               "No extra active sensor. No measured CSI at inference.",
               28, NAVY, weight="semibold", line=1.25)
    return save(im, 3)


# ----------------------------------------------------------------------------
# Slide 4 - dataset
# ----------------------------------------------------------------------------
def slide_dataset():
    im, d = header("03 · DATA", "Scenario 23: real flights, real cameras, real beams.", 4)
    text_block(d, (90, 168, 1800, 220),
               "A stationary receiver with a camera and a 16-element array; a drone with GPS and inertial sensing.",
               24, MUTED)

    # system diagram
    rounded(d, (90, 250, 850, 520), 20, fill=PALE, outline=BORDER, width=1)
    # receiver
    rounded(d, (120, 285, 350, 480), 14, fill=WHITE, outline="#2E6DA4", width=3)
    d.text((145, 305), "FIXED UNIT", font=font(17, "semibold"), fill="#2E6DA4")
    d.text((145, 338), "RGB camera", font=font(23, "semibold"), fill=NAVY)
    d.text((145, 372), "16-element array", font=font(21), fill=INK)
    d.text((145, 404), "60 GHz receiver", font=font(21), fill=INK)
    # drone
    rounded(d, (590, 285, 820, 480), 14, fill=WHITE, outline=MAGENTA, width=3)
    d.text((615, 305), "DRONE", font=font(17, "semibold"), fill=MAGENTA)
    d.text((615, 338), "Quasi-omni TX", font=font(23, "semibold"), fill=NAVY)
    d.text((615, 372), "GPS receiver", font=font(21), fill=INK)
    d.text((615, 404), "Inertial sensors", font=font(21), fill=INK)
    # link
    for yy, col in [(340, TEAL), (365, TEAL_LIGHT), (390, CYAN)]:
        d.arc((365, yy - 20, 575, yy + 60), 300, 60, fill=col, width=3)
    d.text((420, 440), "mmWave link", font=font(18, "semibold"), fill=TEAL)

    # partition table
    rounded(d, (90, 545, 850, 930), 20, fill=WHITE, outline=BORDER, width=1)
    d.text((120, 565), "FIXED PARTITIONS", font=font(19, "semibold"), fill=TEAL)
    rows = [("Train", "6,832"), ("Validation", "3,416"), ("Test", "1,139"),
            ("Fit after merge", "10,248")]
    y = 610
    for label, value in rows:
        d.text((120, y), label, font=font(23), fill=INK)
        d.text((790, y), value, font=font(25, "semibold"), fill=NAVY, anchor="ra")
        d.line((120, y + 38, 790, y + 38), fill="#E6EDF3", width=1)
        y += 58
    d.text((120, 860), "29 of 32 beams observed in the aligned split", font=font(19), fill=MUTED)

    # map
    rounded(d, (900, 250, 1830, 930), 22, fill=WHITE, outline=BORDER, width=1)
    map_path = ROOT / "figures" / "beam_position_map.png"
    # crop out the matplotlib title strip
    src = Image.open(map_path).convert("RGB")
    src = src.crop((0, 78, src.width, src.height - 20))
    tmp = CHARTS / "beam_map_crop.png"
    src.save(tmp)
    paste_contain(im, tmp, (925, 275, 1805, 825), radius=12)
    d = ImageDraw.Draw(im)
    d.text((945, 842), "Normalized drone position, colored by beam index.",
           font=font(17), fill=MUTED)
    d.text((945, 874), "Position helps; it does not determine the beam.",
           font=font(19, "semibold"), fill=NAVY)

    # bottom fact strip
    rounded(d, (90, 950, 850, 990), 10, fill=PALE_GOLD, outline=None)
    d.text((110, 959), "64-beam sweep  →  retain every alternate entry  →  32 candidates",
           font=font(18, "semibold"), fill=GOLD)
    rounded(d, (900, 950, 1830, 990), 10, fill=PALE_BLUE, outline=None)
    d.text((920, 959), "Labels: argmax of measured receive power — not a geometric heuristic.",
           font=font(18, "semibold"), fill="#2E6DA4")
    return save(im, 4)


# ----------------------------------------------------------------------------
# Slide 5 - contributions
# ----------------------------------------------------------------------------
def slide_contributions():
    im, d = header("04 · CONTRIBUTIONS", "Four contributions, one controlled pipeline.", 5)
    text_block(d, (90, 168, 1800, 220),
               "The goal is not only a stronger number; it is a claim that can be inspected.",
               25, MUTED)

    cards = [
        ("01", "Aligned multimodal pipeline", [
            "Image and position joined by sample index.",
            "Leak-free normalization fitted on the fitting split.",
            "Fixed 32-beam target from the measured power sweep.",
        ], TEAL),
        ("02", "Staged EfficientNet-B3 fusion", [
            "1,536-D visual + 256-D proxy + 96-D geometry.",
            "Two fusion stages; early encoders frozen.",
            "The small geometry branch cannot destabilize vision.",
        ], "#2E6DA4"),
        ("03", "Proxy CSI, explicitly defined", [
            "11 deterministic coordinates from (x, y).",
            "Distance, direction, phase-like and attenuation-like terms.",
            "No channel estimator and no extra hardware at inference.",
        ], GOLD),
        ("04", "Evidence beyond clean accuracy", [
            "Top-k ablation and per-class behaviour.",
            "PSI/KS train–test drift audit.",
            "Six input-stress conditions and group Shapley.",
        ], MAGENTA),
    ]
    positions = [(90, 250), (975, 250), (90, 590), (975, 590)]
    for (num, title, items, accent), (x, y) in zip(cards, positions):
        box = (x, y, x + 855, y + 300)
        rounded(d, box, 20, fill=WHITE, outline=BORDER, width=1)
        d.rectangle((x, y, x + 8, y + 300), fill=accent)
        d.text((x + 34, y + 28), num, font=font(34, "semibold"), fill=accent)
        d.text((x + 95, y + 34), title, font=font(28, "semibold"), fill=NAVY)
        bullets(d, (x + 36, y + 100, x + 820, y + 270), items, 21, gap=7, bullet_color=accent)

    rounded(d, (90, 925, 1830, 980), 14, fill=NAVY, outline=None)
    d.text((120, 939), "Headline", font=font(18, "semibold"), fill=CYAN)
    d.text((260, 936), "86.57% Top-1", font=font(24, "semibold"), fill=WHITE)
    d.text((500, 939), "·", font=font(22), fill="#5C7C9A")
    d.text((530, 936), "99.65% Top-3", font=font(24, "semibold"), fill=WHITE)
    d.text((760, 939), "·", font=font(22), fill="#5C7C9A")
    d.text((790, 936), "99.91% Top-5", font=font(24, "semibold"), fill=WHITE)
    d.text((1060, 939), "on the fixed 1,139-sample test partition", font=font(20), fill="#C9D8E8")
    return save(im, 5)


# ----------------------------------------------------------------------------
# Slide 6 - architecture
# ----------------------------------------------------------------------------
def node(d, box, label, sub=None, fill=WHITE, outline="#2E6DA4",
         label_color=NAVY, sub_color=MUTED, title_size=20, sub_size=14, radius=12):
    x1, y1, x2, y2 = box
    rounded(d, box, radius, fill=fill, outline=outline, width=2)
    if sub:
        d.text((x1 + (x2 - x1) / 2, y1 + (y2 - y1) / 2 - 18), label,
               font=font(title_size, "semibold"), fill=label_color, anchor="mm")
        d.text((x1 + (x2 - x1) / 2, y1 + (y2 - y1) / 2 + 14), sub,
               font=font(sub_size), fill=sub_color, anchor="mm")
    else:
        d.text((x1 + (x2 - x1) / 2, y1 + (y2 - y1) / 2), label,
               font=font(title_size, "semibold"), fill=label_color, anchor="mm")


def slide_architecture():
    im, d = header("05 · METHOD", "Three representations, two fusion stages.", 6)
    text_block(d, (90, 168, 1800, 220),
               "Each branch is trained where it can learn; fusion heads then learn cross-modal interactions.",
               24, MUTED)

    # Three branch backgrounds
    rounded(d, (90, 245, 1830, 395), 16, fill="#F7FAFC", outline="#E0E8EF", width=1)
    rounded(d, (90, 410, 1830, 560), 16, fill="#F7FAFC", outline="#E0E8EF", width=1)
    rounded(d, (90, 575, 1830, 725), 16, fill="#F7FAFC", outline="#E0E8EF", width=1)
    d.text((110, 262), "IMAGE", font=font(17, "semibold"), fill="#2E6DA4")
    d.text((110, 427), "POSITION", font=font(17, "semibold"), fill=GREEN)
    d.text((110, 592), "GEOMETRY", font=font(17, "semibold"), fill="#7E57C2")

    # image branch
    node(d, (205, 285, 345, 370), "RGB", "224 × 224", "#EAF2F8", "#2E6DA4", label_color=NAVY)
    arrow(d, (345, 327), (405, 327), "#2E6DA4", 3)
    node(d, (405, 278, 760, 378), "EfficientNet-B3", "pretrained  ·  frozen after image stage", "#DCEBF7", "#2E6DA4", 21, 13)
    arrow(d, (760, 327), (820, 327), "#2E6DA4", 3)
    node(d, (820, 288, 930, 368), "1,536-D", "visual", "#DCEBF7", "#2E6DA4", 20, 13)

    # proxy branch
    node(d, (205, 450, 345, 525), "(x, y)", "GPS position", "#E8F4EE", GREEN, label_color=NAVY)
    arrow(d, (345, 487), (400, 487), GREEN, 3)
    node(d, (400, 443, 560, 535), "11-D", "proxy CSI", "#DDF0E5", GREEN, 19, 13)
    arrow(d, (560, 487), (620, 487), GREEN, 3)
    node(d, (620, 438, 845, 540), "MLP", "11 → 256 · GELU · frozen", "#DDF0E5", GREEN, 20, 13)
    arrow(d, (845, 487), (900, 487), GREEN, 3)
    node(d, (900, 450, 1010, 525), "256-D", "proxy", "#DDF0E5", GREEN, 19, 13)

    # geometry branch
    node(d, (205, 615, 345, 700), "15-D", "motion + geometry", "#F0EAF7", "#7E57C2", 19, 13)
    arrow(d, (345, 657), (405, 657), "#7E57C2", 3)
    node(d, (405, 608, 690, 708), "MLP + LayerNorm", "15 → 128 → 96  ·  trained last", "#E9E0F4", "#7E57C2", 20, 12)
    arrow(d, (690, 657), (750, 657), "#7E57C2", 3)
    node(d, (750, 618, 860, 695), "96-D", "geometry", "#E9E0F4", "#7E57C2", 19, 13)

    # stage 1
    node(d, (1100, 360, 1375, 500), "Stage 1 fusion", "1,792 → 512 → 256", PALE_GOLD, GOLD, 21, 14)
    arrow(d, (930, 327), (1015, 327), "#2E6DA4", 3)
    d.line([(1015, 327), (1015, 415)], fill="#2E6DA4", width=3)
    arrow(d, (1015, 415), (1100, 415), "#2E6DA4", 3)
    arrow(d, (1010, 487), (1055, 487), GREEN, 3)
    d.line([(1055, 487), (1055, 445)], fill=GREEN, width=3)
    arrow(d, (1055, 445), (1100, 445), GREEN, 3)
    d.text((1115, 510), "image + proxy", font=font(14, "semibold"), fill=MUTED)

    # stage 1 output
    arrow(d, (1375, 430), (1435, 430), GOLD, 3)
    node(d, (1435, 390, 1530, 470), "256-D", "joint", PALE_GOLD, GOLD, 19, 13)

    # stage 2
    node(d, (1570, 565, 1830, 690), "Stage 2", "352 → 768 → 384 → 32", PALE_RED, RED, 21, 13)
    arrow(d, (1482, 470), (1482, 580), GOLD, 3)
    arrow(d, (1482, 580), (1570, 580), GOLD, 3)
    arrow(d, (860, 657), (1520, 657), "#7E57C2", 3)
    arrow(d, (1520, 657), (1570, 657), "#7E57C2", 3)
    d.text((1590, 705), "32 beam logits", font=font(15, "semibold"), fill=RED)

    # bottom takeaway
    rounded(d, (90, 770, 1830, 875), 18, fill=NAVY, outline=None)
    d.text((120, 793), "WHY STAGED?", font=font(19, "semibold"), fill=CYAN)
    text_block(d, (300, 785, 1795, 860),
               "The image branch is the strongest learner. It is trained first, frozen, and only then asked to share a representation with the smaller proxy and geometry branches.",
               23, WHITE, line=1.25)
    d.text((90, 905), "At inference, all three encoders run; the auxiliary classification heads used during branch training are discarded.",
           font=font(19), fill=MUTED)
    return save(im, 6)


# ----------------------------------------------------------------------------
# Slide 7 - proxy CSI
# ----------------------------------------------------------------------------
def slide_proxy():
    im, d = header("06 · REPRESENTATION", "Proxy CSI: structure without a channel estimator.", 7)
    text_block(d, (90, 168, 1800, 220),
               "A deterministic lifting of the available position record gives the MLP explicit distance and direction.",
               24, MUTED)

    # formula panel
    rounded(d, (90, 245, 1030, 815), 22, fill="#0B2440", outline="#294B6B", width=2)
    d.text((125, 275), "FROM (x, y) TO ELEVEN COORDINATES", font=font(19, "semibold"), fill=CYAN)
    formulas = [
        ("r", "= √(x² + y²)", "range"),
        ("θ", "= atan2(y, x)", "direction"),
        ("φ", "= 2πr / λ₀", "phase-like"),
        ("a", "= 1 / (r + ε)", "attenuation-like"),
    ]
    y = 330
    for sym, expr, meaning in formulas:
        d.text((130, y), sym, font=font(34, "semibold"), fill=GOLD_LIGHT)
        d.text((185, y + 4), expr, font=font(30, "semibold"), fill=WHITE)
        d.text((690, y + 10), meaning, font=font(19), fill="#93A8BE")
        y += 78
    d.line((130, 645, 990, 645), fill="#294B6B", width=1)
    d.text((130, 665), "c = [r, x, y, θ, sinθ, cosθ, φ, a, log(1+r), a·cosφ, a·sinφ]",
           font=font(22, "semibold"), fill=CYAN)
    d.text((130, 708), "λ₀ = 1: a normalized reference wavelength, so φ is a spatial frequency,",
           font=font(18), fill="#C9D8E8")
    d.text((130, 735), "not a calibrated physical phase.", font=font(18), fill="#C9D8E8")

    # four cards
    cards = [
        ("DISTANCE", "r and log(1+r)", "Separates near and far geometry without letting large ranges dominate.", TEAL),
        ("DIRECTION", "θ, sinθ, cosθ", "Makes angular structure explicit and removes the wrap-around discontinuity.", "#2E6DA4"),
        ("PERIODICITY", "φ, cosφ, sinφ", "Gives the MLP a smooth, periodic basis for range-dependent structure.", GOLD),
        ("DECAY", "a, a·cosφ, a·sinφ", "Adds a distance-dependent amplitude envelope and its quadrature components.", MAGENTA),
    ]
    positions = [(1080, 245), (1460, 245), (1080, 530), (1460, 530)]
    for (kicker, title, body, accent), (x, y) in zip(cards, positions):
        box = (x, y, x + 360, y + 255)
        rounded(d, box, 18, fill=WHITE, outline=BORDER, width=1)
        d.rectangle((x, y, x + 360, y + 6), fill=accent)
        d.text((x + 24, y + 26), kicker, font=font(16, "semibold"), fill=accent)
        d.text((x + 24, y + 56), title, font=font(24, "semibold"), fill=NAVY)
        text_block(d, (x + 24, y + 105, x + 336, y + 235), body, 19, MUTED, line=1.3)

    # warning band
    rounded(d, (90, 850, 1830, 940), 18, fill=PALE_GOLD, outline=GOLD, width=2)
    d.text((120, 872), "NOT MEASURED CSI", font=font(19, "semibold"), fill=GOLD)
    text_block(d, (390, 862, 1800, 930),
               "This is a feature lifting of position. It does not estimate the complex channel and does not add LiDAR, radar or CSI hardware at inference.",
               23, NAVY, weight="semibold", valign="center")
    return save(im, 7)


# ----------------------------------------------------------------------------
# Slide 8 - geometry and drift
# ----------------------------------------------------------------------------
def slide_drift():
    im, d = header("07 · FEATURES & SHIFT", "Motion helps — until the test trajectory moves.", 8)
    text_block(d, (90, 168, 1800, 220),
               "The geometry branch adds motion and nonlinear terms. Those are exactly the features that shift.",
               24, MUTED)

    # geometry vector panel
    rounded(d, (90, 245, 930, 930), 22, fill=PALE, outline=BORDER, width=1)
    d.text((120, 270), "15-D GEOMETRY VECTOR", font=font(19, "semibold"), fill="#7E57C2")
    chips = ["x", "y", "r", "θ", "sinθ", "cosθ", "x²", "y²", "x·y",
             "Δx", "Δy", "v", "ψ", "sinψ", "cosψ"]
    x, y = 120, 320
    for i, chip in enumerate(chips):
        cw = 92 if len(chip) <= 3 else 116
        if x + cw > 900:
            x = 120
            y += 64
        d.rounded_rectangle((x, y, x + cw, y + 48), radius=10,
                            fill=WHITE, outline="#D6C7E8", width=1)
        d.text((x + cw / 2, y + 24), chip, font=font(20, "semibold"), fill="#5E3F92", anchor="mm")
        x += cw + 10
    text_block(d, (120, 690, 900, 900),
               "Δx and Δy are computed only after sorting each partition by sample index. "
               "All geometry statistics are standardized with means and standard deviations fitted on the fitting partition.",
               21, MUTED, line=1.35)

    # drift chart
    rounded(d, (970, 245, 1830, 760), 22, fill=WHITE, outline=BORDER, width=1)
    d.text((1000, 268), "TRAIN–TEST DRIFT (PSI)", font=font(18, "semibold"), fill=TEAL)
    paste_contain(im, CHART_DRIFT, (990, 305, 1810, 735), radius=8)
    d = ImageDraw.Draw(im)
    d.text((1000, 782), "Beam-label marginal is stable:  JS divergence = 0.0081",
           font=font(18, "semibold"), fill=NAVY)
    d.text((1000, 812), "Speed, Δx and Δy are high; heading and static geometry are low.",
           font=font(18), fill=MUTED)

    rounded(d, (970, 850, 1830, 930), 14, fill=PALE_RED, outline="#E7BDB9", width=1)
    d.text((995, 864), "WHY IT MATTERS", font=font(16, "semibold"), fill=RED)
    d.text((995, 890), "Adding motion features helps only if the test trajectory resembles the training one.",
           font=font(18, "semibold"), fill=NAVY)
    return save(im, 8)


# ----------------------------------------------------------------------------
# Slide 9 - training
# ----------------------------------------------------------------------------
def slide_training():
    im, d = header("08 · TRAINING", "Train each branch where it can learn.", 9)
    text_block(d, (90, 168, 1800, 220),
               "A staged schedule turns a multi-branch model into a sequence of well-posed sub-problems.",
               24, MUTED)

    stages = [
        ("01", "IMAGE ONLY", "20 epochs", [
            "AdamW; lr 5e-5 backbone",
            "lr 3e-4 classification head",
            "EfficientNet-B3 adaptation",
        ], "#2E6DA4", "image encoder learns"),
        ("02", "PROXY ONLY", "100 epochs", [
            "Adam; lr 3e-4",
            "weight decay 1e-3",
            "11-D proxy → 256-D MLP",
        ], GREEN, "proxy encoder learns"),
        ("03", "IMAGE + PROXY", "20 epochs", [
            "Encoders frozen",
            "Fusion head: 512 → 256",
            "AdamW; lr 3e-4",
        ], GOLD, "cross-modal head learns"),
        ("04", "GEOMETRY + HEAD", "32 epochs", [
            "Geometry encoder + final head",
            "lr 4e-4; cosine annealing",
            "Clip 1.0; label smoothing 0.03",
        ], MAGENTA, "small branch added last"),
    ]
    x = 90
    for num, name, epochs, items, accent, note in stages:
        box = (x, 260, x + 410, 700)
        rounded(d, box, 20, fill=WHITE, outline=BORDER, width=1)
        d.rectangle((x, 260, x + 410, 268), fill=accent)
        d.text((x + 26, 285), num, font=font(34, "semibold"), fill=accent)
        d.text((x + 90, 292), name, font=font(22, "semibold"), fill=NAVY)
        d.text((x + 26, 345), epochs, font=font(18, "semibold"), fill=accent)
        bullets(d, (x + 26, 390, x + 385, 610), items, 19, gap=10, bullet_color=accent)
        rounded(d, (x + 26, 625, x + 384, 672), 10, fill=PALE, outline=None)
        d.text((x + 42, 638), note, font=font(17, "semibold"), fill=MUTED)
        if x < 1400:
            arrow(d, (x + 410, 480), (x + 450, 480), "#A8B6C4", 3, 10)
        x += 460

    # training-order note
    d.text((90, 733), "Each stage freezes the encoder learned before it; the arrows show the training order.",
           font=font(18), fill=MUTED)

    rounded(d, (90, 790, 1830, 930), 18, fill=NAVY, outline=None)
    d.text((120, 812), "COMMON PROTOCOL", font=font(18, "semibold"), fill=CYAN)
    text_block(d, (120, 845, 1800, 915),
               "Batch 16  ·  seed 42  ·  10,248 fitting samples  ·  normalization fitted on fitting data only  ·  fixed 1,139-sample test partition",
               23, WHITE, weight="semibold", line=1.25)
    d.text((120, 950), "Caveat: in the current notebook, the fixed test partition is monitored during the epoch sweep to retain the best checkpoint.",
           font=font(18), fill=RED)
    return save(im, 9)


# ----------------------------------------------------------------------------
# Slide 10 - results
# ----------------------------------------------------------------------------
def slide_results():
    im, d = header("09 · RESULTS", "Vision dominates; proxy CSI adds a consistent gain.", 10)
    text_block(d, (90, 168, 1800, 220),
               "Official fixed Scenario 23 partitions: 6,832 train / 3,416 validation / 1,139 test.",
               24, MUTED)

    # big stats
    stats = [
        ("86.57%", "Top-1", "Image + proxy", TEAL),
        ("99.65%", "Top-3", "4 misses / 1,139", "#2E6DA4"),
        ("99.91%", "Top-5", "1 miss / 1,139", GOLD),
    ]
    x = 90
    for value, label, sub, accent in stats:
        box = (x, 245, x + 540, 410)
        rounded(d, box, 20, fill=WHITE, outline=BORDER, width=1)
        d.rectangle((x, 245, x + 540, 251), fill=accent)
        d.text((x + 30, 270), value, font=font(58, "semibold"), fill=NAVY)
        d.text((x + 34, 342), label, font=font(20, "semibold"), fill=accent)
        d.text((x + 34, 372), sub, font=font(18), fill=MUTED)
        x += 570

    # table
    rounded(d, (90, 450, 1120, 890), 20, fill=WHITE, outline=BORDER, width=1)
    d.text((120, 472), "ABLATION", font=font(18, "semibold"), fill=TEAL)
    d.text((930, 474), "Top-1 / Top-3 / Top-5 (%)", font=font(16), fill=FAINT, anchor="ra")
    rows = [
        ("Proxy only", 60.32, 91.04, 97.72, "#9AA8B7", ""),
        ("Image only", 85.43, 99.56, 99.82, "#2E6DA4", ""),
        ("Image + proxy", 86.57, 99.65, 99.91, TEAL, "+1.14 pp vs image"),
        ("Full fusion", 86.39, 99.30, 99.82, GOLD, "−0.18 pp vs image + proxy"),
    ]
    y = 520
    for name, t1, t3, t5, color, delta in rows:
        if name == "Image + proxy":
            d.rounded_rectangle((110, y - 8, 1100, y + 72), radius=12, fill="#E8F6F6")
        d.text((125, y + 8), name, font=font(22, "semibold"), fill=NAVY)
        # data bar for Top-1
        bar_x, bar_w = 420, 330
        d.rounded_rectangle((bar_x, y + 22, bar_x + bar_w, y + 44), radius=8, fill="#EDF2F6")
        d.rounded_rectangle((bar_x, y + 22, bar_x + int(bar_w * t1 / 100), y + 44),
                            radius=8, fill=color)
        d.text((bar_x + bar_w + 14, y + 12), f"{t1:.2f}", font=font(22, "semibold"), fill=NAVY)
        d.text((840, y + 12), f"{t3:.2f}", font=font(19), fill=INK)
        d.text((975, y + 12), f"{t5:.2f}", font=font(19), fill=INK)
        if delta:
            d.text((125, y + 44), delta, font=font(15, "semibold"),
                   fill=(TEAL if delta.startswith("+") else (RED if delta.startswith("−") else FAINT)))
        y += 88

    # right: reading the table
    rounded(d, (1160, 450, 1830, 890), 20, fill=PALE, outline=BORDER, width=1)
    d.text((1190, 472), "WHAT CHANGED", font=font(18, "semibold"), fill=MAGENTA)
    items = [
        ("+25.11 pp", "Image over proxy alone", "Vision is the dominant single modality.", "#2E6DA4"),
        ("+1.14 pp", "Proxy over image alone", "Position lifting adds complementary signal.", TEAL),
        ("−0.18 pp", "Geometry over image + proxy", "Motion features are redundant and drift.", GOLD),
    ]
    y = 520
    for value, title, body, color in items:
        d.text((1190, y), value, font=font(32, "semibold"), fill=color)
        d.text((1190, y + 44), title, font=font(19, "semibold"), fill=NAVY)
        text_block(d, (1190, y + 74, 1800, y + 120), body, 18, MUTED, line=1.2)
        y += 118

    # footnote
    d.text((90, 920), "Best-observed checkpoints; single seed. A later stratified 80/20 re-run gives 86.92% (image + proxy) and 87.14% (full fusion) on a different split — not directly comparable.",
           font=font(16), fill=FAINT)
    return save(im, 10)


# ----------------------------------------------------------------------------
# Slide 11 - operational top-k
# ----------------------------------------------------------------------------
def slide_topk():
    im, d = header("10 · OPERATIONAL VIEW", "From 32 beams to a three-beam shortlist.", 11)
    text_block(d, (90, 168, 1800, 220),
               "Top-k accuracy is the metric that maps to beam refinement: how small a shortlist still contains the best beam?",
               24, MUTED)

    # beam grid
    rounded(d, (90, 245, 900, 710), 22, fill="#0B2440", outline="#294B6B", width=2)
    d.text((120, 270), "ILLUSTRATIVE 32-BEAM CODEBOOK", font=font(18, "semibold"), fill=CYAN)
    cols, rows = 8, 4
    cell, gap = 78, 12
    start_x, start_y = 132, 300
    highlight = {10, 11, 18}
    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            x = start_x + c * (cell + gap)
            y = start_y + r * (cell + gap)
            if idx in highlight:
                fill = TEAL if idx == 10 else "#1E6A78"
                outline = CYAN if idx == 10 else "#2F8C9A"
                text_color = WHITE
            else:
                fill = "#123351"
                outline = "#23486A"
                text_color = "#6F8CA6"
            d.rounded_rectangle((x, y, x + cell, y + cell), radius=12, fill=fill,
                                outline=outline, width=2)
            d.text((x + cell / 2, y + cell / 2), f"{idx + 1:02d}", font=font(18, "semibold"),
                   fill=text_color, anchor="mm")
    d.text((120, 658), "Serving beam (illustrative)", font=font(16), fill=CYAN)
    d.rounded_rectangle((120, 684, 138, 700), radius=4, fill="#1E6A78")
    d.text((148, 679), "Top-3 shortlist", font=font(16), fill="#C9D8E8")

    # big operational numbers
    rounded(d, (940, 245, 1830, 410), 20, fill=WHITE, outline=BORDER, width=1)
    d.text((970, 268), "RESIDUAL MISSES ON THE FIXED TEST PARTITION", font=font(17, "semibold"), fill=TEAL)
    d.text((970, 305), "4", font=font(64, "semibold"), fill=NAVY)
    d.text((1030, 330), "of 1,139 samples at Top-3", font=font(24, "semibold"), fill=INK)
    d.text((970, 380), "1", font=font(44, "semibold"), fill=GOLD)
    d.text((1005, 390), "of 1,139 samples at Top-5", font=font(21), fill=MUTED)

    # coverage chart
    rounded(d, (940, 440, 1830, 890), 20, fill=WHITE, outline=BORDER, width=1)
    d.text((970, 462), "PROBABILITY THE CORRECT BEAM IS IN THE SHORTLIST", font=font(17, "semibold"), fill=TEAL)
    paste_contain(im, CHART_COVERAGE, (960, 495, 1810, 865), radius=8)

    rounded(d, (90, 730, 900, 890), 20, fill=PALE_GREEN, outline="#B7D8C7", width=2)
    d.text((120, 752), "THE OPERATIONAL TRADE", font=font(17, "semibold"), fill=GREEN)
    d.text((120, 785), "32 → 3 measurements", font=font(38, "semibold"), fill=NAVY)
    d.text((120, 835), "≈ 10.7× fewer beam measurements, with a 0.35% residual miss rate.",
           font=font(20), fill=MUTED)

    d.text((90, 920), "Top-k values are from the image + proxy model; full fusion is 0.35 points lower at Top-3 and 0.09 lower at Top-5.",
           font=font(16), fill=FAINT)
    return save(im, 11)


# ----------------------------------------------------------------------------
# Slide 12 - robustness
# ----------------------------------------------------------------------------
def slide_robustness():
    im, d = header("11 · ROBUSTNESS", "The modalities fail in different ways.", 12)
    text_block(d, (90, 168, 1800, 220),
               "Six deterministic test-time perturbations isolate what happens when one input loses its information.",
               24, MUTED)

    rounded(d, (90, 245, 1190, 930), 22, fill=WHITE, outline=BORDER, width=1)
    d.text((120, 268), "TOP-1 ACCURACY UNDER CONTROLLED PERTURBATION (%)", font=font(17, "semibold"), fill=TEAL)
    paste_contain(im, CHART_HEATMAP, (110, 305, 1170, 900), radius=8)

    # right cards
    cards = [
        ("CAMERA FAILS", "Proxy carries", "Black image: image-only 23.2%, fusion 44.6%.", "#2E6DA4"),
        ("PROXY MISSING", "Fusion collapses", "Zeroed proxy: fusion 8.5%, image-only 85.4%.", RED),
        ("NLOS-LIKE", "Vision holds", "Proxy perturbed: 84.1% (−2.5 pp from clean).", GOLD),
    ]
    y = 245
    for kicker, title, body, accent in cards:
        box = (1230, y, 1830, y + 205)
        rounded(d, box, 18, fill=WHITE, outline=BORDER, width=1)
        d.rectangle((1230, y, 1238, y + 205), fill=accent)
        d.text((1260, y + 22), kicker, font=font(16, "semibold"), fill=accent)
        d.text((1260, y + 50), title, font=font(27, "semibold"), fill=NAVY)
        text_block(d, (1260, y + 100, 1800, y + 180), body, 20, MUTED, line=1.25)
        y += 225

    rounded(d, (1230, 920, 1830, 965), 12, fill=PALE_RED, outline="#E7BDB9", width=1)
    d.text((1250, 933), "Fix: modality dropout, presence indicators, reliability-aware gating.",
           font=font(18, "semibold"), fill=RED)
    return save(im, 12)


# ----------------------------------------------------------------------------
# Slide 13 - XAI
# ----------------------------------------------------------------------------
def slide_xai():
    im, d = header("12 · EXPLANATION", "Both modalities matter — and the fusion head knows it too well.", 13)
    text_block(d, (90, 168, 1800, 220),
               "Group Shapley attributes the joint prediction; conditioned attributions show how the split changes under stress.",
               24, MUTED)

    rounded(d, (90, 245, 1050, 760), 22, fill=WHITE, outline=BORDER, width=1)
    d.text((120, 268), "GLOBAL GROUP SHAPLEY (TOP-1, PERCENTAGE POINTS)", font=font(17, "semibold"), fill=TEAL)
    paste_contain(im, CHART_SHAPLEY, (110, 300, 1030, 735), radius=8)
    d.text((120, 780), "Chance 3.12  →  image +54.28  →  proxy +29.17  →  joint 86.57",
           font=font(19, "semibold"), fill=NAVY)

    # conditioned insights
    rounded(d, (1090, 245, 1830, 930), 22, fill=PALE, outline=BORDER, width=1)
    d.text((1120, 268), "WHEN ONE MODALITY DEGRADES", font=font(18, "semibold"), fill=MAGENTA)
    rows = [
        ("CLEAN", "+54.3", "+29.2", "both contribute"),
        ("BLACK IMAGE", "+2.2", "+39.3", "proxy attribution rises"),
        ("ZEROED PROXY", "+43.0", "−37.6", "joint still collapses to 8.5%"),
        ("PROXY NOISE", "+64.6", "−3.2", "image takes over, but fusion drops"),
    ]
    y = 320
    for label, image_phi, proxy_phi, note in rows:
        d.text((1120, y), label, font=font(16, "semibold"), fill=MUTED)
        d.text((1120, y + 26), image_phi, font=font(25, "semibold"), fill="#2E6DA4")
        d.text((1215, y + 34), "image", font=font(15), fill=FAINT)
        d.text((1300, y + 26), proxy_phi, font=font(25, "semibold"), fill=GOLD)
        d.text((1405, y + 34), "proxy", font=font(15), fill=FAINT)
        text_block(d, (1490, y + 26, 1800, y + 80), note, 16, INK, line=1.2)
        d.line((1120, y + 92, 1800, y + 92), fill="#DCE5EC", width=1)
        y += 112
    text_block(d, (1120, 790, 1800, 910),
               "The joint model does not learn a clean fallback policy. It learns a joint interface that over-trusts the proxy geometry.",
               19, NAVY, weight="semibold", line=1.3)
    return save(im, 13)


# ----------------------------------------------------------------------------
# Slide 14 - limitations
# ----------------------------------------------------------------------------
def slide_limitations():
    im, d = header("13 · BOUNDARIES", "What this evidence does — and does not — establish.", 14)
    text_block(d, (90, 168, 1800, 220),
               "The result is a strong fixed-split study and a reliability audit, not a deployment claim.",
               25, MUTED)

    cards = [
        ("01", "One scenario, one split, one seed", [
            "No cross-site, cross-weather or repeated-seed evidence.",
            "The fixed trajectory is a deliberately hard but narrow test.",
        ], "#2E6DA4"),
        ("02", "Test-partition checkpoint selection", [
            "Best checkpoints were retained while monitoring the official test set.",
            "The reported numbers are best-observed, potentially optimistic.",
        ], GOLD),
        ("03", "Synthetic stress, not field failures", [
            "Black frames and zero vectors are diagnostics.",
            "They do not cover the full distribution of camera or radio failures.",
        ], MAGENTA),
        ("04", "No edge or protocol measurements", [
            "Latency, memory, energy and beam-training overhead are unmeasured.",
            "Top-k is a proxy for system cost, not a full link budget.",
        ], RED),
    ]
    positions = [(90, 250), (975, 250), (90, 590), (975, 590)]
    for (num, title, items, accent), (x, y) in zip(cards, positions):
        box = (x, y, x + 855, y + 300)
        rounded(d, box, 20, fill=WHITE, outline=BORDER, width=1)
        d.rectangle((x, y, x + 8, y + 300), fill=accent)
        d.text((x + 30, y + 26), num, font=font(34, "semibold"), fill=accent)
        d.text((x + 90, y + 30), title, font=font(26, "semibold"), fill=NAVY)
        bullets(d, (x + 34, y + 100, x + 820, y + 275), items, 20, gap=10, bullet_color=accent)

    rounded(d, (90, 925, 1830, 980), 14, fill=NAVY, outline=None)
    d.text((120, 939), "The claim", font=font(18, "semibold"), fill=CYAN)
    d.text((235, 936), "a strong fixed-split result and an honest reliability audit — not deployment readiness.",
           font=font(22, "semibold"), fill=WHITE)
    return save(im, 14)


# ----------------------------------------------------------------------------
# Slide 15 - conclusion
# ----------------------------------------------------------------------------
def slide_conclusion():
    im, d = header("14 · CONCLUSION", "A transparent predictor — with a clear path to trust.", 15)

    # conclusions
    rounded(d, (90, 200, 1080, 890), 22, fill=WHITE, outline=BORDER, width=1)
    d.text((120, 225), "WHAT WE ESTABLISHED", font=font(18, "semibold"), fill=TEAL)
    items = [
        ("86.57% Top-1", "Camera + proxy CSI on the fixed 1,139-sample partition; 99.91% Top-5."),
        ("+1.14 pp", "Proxy lifting improves on image-only. Extra geometry does not help here."),
        ("Motion drift", "The split shifts in speed and displacement, not in the beam marginal."),
        ("Brittle fusion", "Zeroing the proxy collapses the joint model; reliability-aware gating is needed."),
    ]
    y = 285
    for i, (headline, body) in enumerate(items, 1):
        d.text((120, y), f"0{i}", font=font(22, "semibold"), fill=TEAL)
        d.text((180, y - 4), headline, font=font(28, "semibold"), fill=NAVY)
        text_block(d, (180, y + 40, 1030, y + 110), body, 20, MUTED, line=1.25)
        y += 145

    # next steps
    rounded(d, (1120, 200, 1830, 890), 22, fill=PALE, outline=BORDER, width=1)
    d.text((1150, 225), "NEXT STEPS", font=font(18, "semibold"), fill=MAGENTA)
    steps = [
        ("01", "Validation-only selection", "Remove test-set monitoring; report once."),
        ("02", "Multi-seed + cross-scenario", "Test repeated runs, sites and weather."),
        ("03", "Modality dropout + gating", "Learn to detect and down-weight a bad input."),
        ("04", "Temporal beam tracking", "Use past beams and trajectory history."),
        ("05", "Edge measurements", "Latency, memory, energy, beam-training overhead."),
    ]
    y = 285
    for num, title, body in steps:
        d.text((1150, y), num, font=font(21, "semibold"), fill=MAGENTA)
        d.text((1205, y - 3), title, font=font(23, "semibold"), fill=NAVY)
        text_block(d, (1205, y + 34, 1790, y + 82), body, 18, MUTED, line=1.2)
        y += 112

    rounded(d, (90, 925, 1830, 980), 14, fill=NAVY, outline=None)
    d.text((120, 938), "Thank you — questions.", font=font(25, "semibold"), fill=WHITE)
    d.text((1800, 941), "DeepSense BRAC  ·  24 November 2026", font=font(18), fill="#93A8BE", anchor="ra")
    return save(im, 15)


# ----------------------------------------------------------------------------
# Slide 16 - backup
# ----------------------------------------------------------------------------
def slide_backup():
    im, d = header("APPENDIX", "Backup: tables, protocol notes, references.", 16)
    text_block(d, (90, 168, 1800, 220),
               "Not part of the main talk. Use for exact numbers and comparability questions.",
               22, MUTED)

    # official table
    rounded(d, (90, 245, 1040, 620), 20, fill=WHITE, outline=BORDER, width=1)
    d.text((120, 265), "OFFICIAL FIXED-SPLIT RESULTS", font=font(16, "semibold"), fill=TEAL)
    headers = ["Model", "Top-1", "Top-3", "Top-5"]
    xs = [120, 620, 760, 900]
    for h, x in zip(headers, xs):
        d.text((x, 305), h, font=font(16, "semibold"), fill=MUTED)
    rows = [
        ("Proxy only", "60.32", "91.04", "97.72"),
        ("Image only", "85.43", "99.56", "99.82"),
        ("Image + proxy", "86.57", "99.65", "99.91"),
        ("Full fusion", "86.39", "99.30", "99.82"),
    ]
    y = 345
    for i, (name, a, b, c) in enumerate(rows):
        if i == 2:
            d.rounded_rectangle((105, y - 6, 1025, y + 50), radius=8, fill="#E8F6F6")
        d.text((120, y), name, font=font(17, "semibold"), fill=NAVY)
        for val, x in zip((a, b, c), xs[1:]):
            d.text((x, y), val, font=font(17), fill=INK)
        y += 58

    # stress table
    rounded(d, (1080, 245, 1830, 620), 20, fill=WHITE, outline=BORDER, width=1)
    d.text((1110, 265), "STRESS TEST (TOP-1 %)", font=font(16, "semibold"), fill=TEAL)
    d.text((1110, 300), "Condition", font=font(14), fill=MUTED)
    d.text((1460, 300), "Proxy", font=font(14), fill=MUTED)
    d.text((1560, 300), "Image", font=font(14), fill=MUTED)
    d.text((1660, 300), "Im+proxy", font=font(14), fill=MUTED)
    stress = [
        ("Clean", "60.32", "85.43", "86.57"),
        ("Black image", "60.32", "23.18", "44.60"),
        ("25% brightness", "60.32", "25.37", "54.08"),
        ("Zeroed proxy", "4.83", "85.43", "8.52"),
        ("NLOS-like", "31.43", "85.43", "84.11"),
        ("Proxy noise", "17.56", "85.43", "64.53"),
    ]
    y = 335
    for name, a, b, c in stress:
        d.text((1110, y), name, font=font(14), fill=INK)
        d.text((1460, y), a, font=font(14), fill=INK)
        d.text((1560, y), b, font=font(14), fill=INK)
        d.text((1660, y), c, font=font(14), fill=INK)
        y += 42

    # consistency check
    rounded(d, (90, 645, 1040, 790), 18, fill=PALE_GOLD, outline="#E8D3A5", width=1)
    d.text((120, 665), "LATER STRATIFIED 80/20 RE-RUN (NOT DIRECTLY COMPARABLE)", font=font(15, "semibold"), fill=GOLD)
    d.text((120, 700), "Proxy 60.71  ·  Image 84.28  ·  Image + proxy 86.92  ·  Full fusion 87.14",
           font=font(17, "semibold"), fill=NAVY)
    d.text((120, 735), "Random-stratified 80/20 split (9,109 / 2,278); not directly comparable to the fixed partition.",
           font=font(14), fill=MUTED)
    d.text((120, 760), "The top two variants swap order relative to the fixed split, so neither gap is conclusive.",
           font=font(14), fill=MUTED)

    # protocol / references
    rounded(d, (1080, 645, 1830, 970), 18, fill=PALE, outline=BORDER, width=1)
    d.text((1110, 665), "PROTOCOL & KEY REFERENCES", font=font(15, "semibold"), fill=MAGENTA)
    lines = [
        "6,832 train / 3,416 val / 1,139 test; 29 of 32 beams observed.",
        "64-beam sweep → retain alternate entries → 32 candidates.",
        "Batch 16 · seed 42 · AdamW · label smoothing 0.03.",
        "Stages: 20 / 100 / 20 / 32 epochs.",
        "",
        "Charan et al., GLOBECOM 2022 (position + camera).",
        "Alkhateeb et al., IEEE Commun. Mag. 2023 (DeepSense 6G).",
        "Morais et al., ICC 2023 (GPS utility and limits).",
        "Jiang & Alkhateeb, GLOBECOM Wkshps 2022 (vision).",
        "Tan & Le, ICML 2019 (EfficientNet).",
    ]
    y = 700
    for line in lines:
        d.text((1110, y), line, font=font(14), fill=INK)
        y += 24

    d.text((90, 825), "Full paper: Efficient Multimodal Beam Prediction for Real-World 6G UAV Communications via Camera and Geometry-Derived Proxy CSI Fusion.",
           font=font(15, italic=True), fill=FAINT)
    return save(im, 16)


# ----------------------------------------------------------------------------
# Assemble
# ----------------------------------------------------------------------------
print("Building slides ...")
slide_paths = [
    slide_title(),
    slide_motivation(),
    slide_design_space(),
    slide_dataset(),
    slide_contributions(),
    slide_architecture(),
    slide_proxy(),
    slide_drift(),
    slide_training(),
    slide_results(),
    slide_topk(),
    slide_robustness(),
    slide_xai(),
    slide_limitations(),
    slide_conclusion(),
    slide_backup(),
]

# contact sheet
thumb_w, thumb_h = 480, 270
cols, rows = 4, 4
sheet = Image.new("RGB", (cols * (thumb_w + 20) + 20, rows * (thumb_h + 44) + 20), "#E8EEF3")
sd = ImageDraw.Draw(sheet)
for i, p in enumerate(slide_paths):
    thumb = Image.open(p).resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
    x = 20 + (i % cols) * (thumb_w + 20)
    y = 20 + (i // cols) * (thumb_h + 44)
    sheet.paste(thumb, (x, y))
    sd.text((x + 4, y + thumb_h + 8), f"{i + 1:02d}", font=font(16, "semibold"), fill=NAVY)
sheet.save(ASSETS / "contact_sheet.png")

# PPTX
print("Writing PPTX ...")
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]
for i, path in enumerate(slide_paths, 1):
    slide = prs.slides.add_slide(blank)
    slide.shapes.add_picture(str(path), 0, 0, width=prs.slide_width, height=prs.slide_height)
    notes = slide.notes_slide.notes_text_frame
    notes.text = NOTES.get(i, "")

pptx_path = ROOT / "DeepSense_BRAC_Beam_Prediction_2026-11-24.pptx"
prs.save(pptx_path)

# speaker notes markdown
notes_md = ROOT / "DeepSense_BRAC_Beam_Prediction_Speaker_Notes.md"
with notes_md.open("w", encoding="utf-8") as f:
    f.write("# DeepSense BRAC — Presentation Speaker Notes\n\n")
    f.write("**Deck:** `DeepSense_BRAC_Beam_Prediction_2026-11-24.pptx`  \n")
    f.write("**Date:** 24 November 2026  \n")
    f.write("**Official results:** fixed Scenario 23 split, 1,139 test samples.\n\n")
    f.write("## Suggested timing\n\n")
    f.write("- 15-minute path: slides 1–15 at ~45–60 s each; skip slide 16 (backup).\n")
    f.write("- 10-minute path: 1, 2, 4, 6, 7, 10, 11, 12, 14, 15; keep 16 for Q&A.\n")
    f.write("- The 15-minute path leaves ~30 s for transitions; the results and robustness slides are the core.\n\n")
    for i in range(1, TOTAL + 1):
        f.write(f"## Slide {i:02d}\n\n{NOTES.get(i, '')}\n\n")

print(f"PPTX: {pptx_path}")
print(f"Slides: {len(slide_paths)}")
print(f"Contact sheet: {ASSETS / 'contact_sheet.png'}")
