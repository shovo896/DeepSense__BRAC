from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pptx import Presentation
from pptx.util import Inches
import matplotlib.pyplot as plt
import numpy as np


W, H = 1920, 1080
ROOT = Path(r"E:\DeepsenseBracu\DeepSense__BRAC")
OUT = Path(r"C:\Users\Shuvo\Downloads")
ASSETS = ROOT / "paper93_presentation_assets"
SLIDES = ASSETS / "slides"
ASSETS.mkdir(exist_ok=True)
SLIDES.mkdir(exist_ok=True)

NAVY = "#0B1F3A"
NAVY2 = "#14345C"
MAGENTA = "#A21A61"
TEAL = "#119DA4"
GOLD = "#E5A72D"
INK = "#172033"
MUTED = "#596579"
PALE = "#EEF3F8"
WHITE = "#FFFFFF"
RED = "#B42318"
GREEN = "#147D64"


def font(size, bold=False, italic=False):
    if bold and italic:
        p = r"C:\Windows\Fonts\arialbi.ttf"
    elif bold:
        p = r"C:\Windows\Fonts\arialbd.ttf"
    elif italic:
        p = r"C:\Windows\Fonts\ariali.ttf"
    else:
        p = r"C:\Windows\Fonts\arial.ttf"
    return ImageFont.truetype(p, size)


def rounded(draw, box, fill, radius=24, outline=None, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def wrap_lines(draw, text, fnt, max_width):
    lines = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        words = paragraph.split()
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if draw.textbbox((0, 0), trial, font=fnt)[2] <= max_width:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


def text_box(draw, box, text, size=34, color=INK, bold=False, italic=False,
             align="left", valign="top", spacing=1.18):
    x1, y1, x2, y2 = box
    fnt = font(size, bold, italic)
    lines = wrap_lines(draw, text, fnt, x2 - x1)
    line_h = int(size * spacing)
    total_h = len(lines) * line_h
    y = y1 if valign == "top" else y1 + (y2 - y1 - total_h) / 2
    for line in lines:
        bb = draw.textbbox((0, 0), line, font=fnt)
        tw = bb[2] - bb[0]
        if align == "center":
            x = x1 + (x2 - x1 - tw) / 2
        elif align == "right":
            x = x2 - tw
        else:
            x = x1
        draw.text((x, y), line, font=fnt, fill=color)
        y += line_h
    return y


def bullet_list(draw, box, items, size=32, color=INK, bullet_color=TEAL,
                gap=22, bullet="•"):
    x1, y, x2, y2 = box
    fnt = font(size)
    bf = font(size, True)
    for item in items:
        lines = wrap_lines(draw, item, fnt, x2 - x1 - 50)
        draw.text((x1, y - 1), bullet, font=bf, fill=bullet_color)
        for i, line in enumerate(lines):
            draw.text((x1 + 42, y), line, font=fnt, fill=color)
            y += int(size * 1.22)
        y += gap
    return y


def base_slide(title, number, subtitle=None):
    im = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 118), fill=NAVY)
    d.rectangle((0, 112, W, 118), fill=MAGENTA)
    text_box(d, (80, 28, 1640, 100), title, 46, WHITE, True, valign="center")
    if subtitle:
        text_box(d, (80, 126, 1800, 175), subtitle, 23, MUTED)
    d.text((1785, 1020), f"{number:02d}", font=font(22, True), fill=MUTED)
    d.text((80, 1022), "IEEE WIECON-ECE 2026  |  Paper 93", font=font(20), fill=MUTED)
    return im, d


def paste_fit(canvas, img_path, box, contain=True, radius=0):
    x1, y1, x2, y2 = map(int, box)
    img = Image.open(img_path).convert("RGB")
    bw, bh = x2 - x1, y2 - y1
    ratio = min(bw / img.width, bh / img.height) if contain else max(bw / img.width, bh / img.height)
    nw, nh = int(img.width * ratio), int(img.height * ratio)
    img = img.resize((nw, nh), Image.Resampling.LANCZOS)
    if not contain:
        left = max(0, (nw - bw) // 2)
        top = max(0, (nh - bh) // 2)
        img = img.crop((left, top, left + bw, top + bh))
        nw, nh = bw, bh
    px, py = x1 + (bw - nw) // 2, y1 + (bh - nh) // 2
    if radius:
        mask = Image.new("L", (nw, nh), 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle((0, 0, nw, nh), radius=radius, fill=255)
        canvas.paste(img, (px, py), mask)
    else:
        canvas.paste(img, (px, py))


def arrow(draw, start, end, color=TEAL, width=8, head=18):
    x1, y1 = start
    x2, y2 = end
    draw.line((x1, y1, x2, y2), fill=color, width=width)
    ang = np.arctan2(y2 - y1, x2 - x1)
    for delta in (2.55, -2.55):
        xa = x2 + head * np.cos(ang + delta)
        ya = y2 + head * np.sin(ang + delta)
        draw.line((x2, y2, xa, ya), fill=color, width=width)


def save_slide(im, idx):
    path = SLIDES / f"slide_{idx:02d}.png"
    im.save(path, quality=95)
    return path


# Crop conference logo from the already prepared online-request form.
online_page = ROOT / "online_page.png"
logo_path = ASSETS / "wiecon_logo.png"
if online_page.exists():
    pg = Image.open(online_page).convert("RGB")
    logo = pg.crop((344, 138, 502, 278))
    logo.save(logo_path)


# Results plot (actual values from Table III).
variants_short = ["Q + Adam\n+ gated", "Random + Adam\n+ gated", "Q + SGD\n+ gated",
                  "Q + Adam\n+ cold", "Q + Adam\n+ direct"]
mse = np.array([0.02355, 0.02443, 0.02497, 0.02288, 0.02380])
mse_ci = np.array([0.00162, 0.00301, 0.00140, 0.00092, 0.00188])
updates = np.array([4128, 4224, 4184, 3320, 3344])
r2 = np.array([0.9616, 0.9602, 0.9593, 0.9627, 0.9612])
colors = [MAGENTA, TEAL, GOLD, GREEN, NAVY2]

plt.rcParams.update({"font.family": "Arial", "font.size": 14})
fig, ax = plt.subplots(figsize=(11, 5.4), dpi=180)
y = np.arange(len(mse))
ax.errorbar(mse, y, xerr=mse_ci, fmt="none", ecolor="#667085", capsize=6, lw=2.2, zorder=1)
for i in range(len(mse)):
    ax.scatter(mse[i], y[i], s=180, color=colors[i], edgecolor="white", linewidth=1.5, zorder=3)
    ax.text(mse[i] + 0.00012, y[i] - 0.15, f"{mse[i]:.5f} ± {mse_ci[i]:.5f}", fontsize=12, color=INK)
ax.set_yticks(y, variants_short)
ax.invert_yaxis()
ax.set_xlabel("Test MSE (mean ± 95% Student-t interval half-width)")
ax.grid(axis="x", alpha=.25)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.tight_layout()
mse_plot = ASSETS / "mse_intervals.png"
fig.savefig(mse_plot, transparent=True, bbox_inches="tight")
plt.close(fig)

fig, ax = plt.subplots(figsize=(10.8, 5.5), dpi=180)
for i, label in enumerate(variants_short):
    ax.scatter(updates[i], mse[i], s=210, color=colors[i], edgecolor="white", linewidth=1.5)
    dx = 32 if i != 1 else -280
    dy = 0.00012 if i not in (2, 3) else (-0.00028 if i == 2 else 0.00012)
    ax.text(updates[i] + dx, mse[i] + dy, label.replace("\n", " "), fontsize=11, color=INK)
ax.set_xlabel("Mean gradient updates")
ax.set_ylabel("Test MSE (lower is better)")
ax.grid(alpha=.25)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
trade_plot = ASSETS / "compute_tradeoff.png"
fig.savefig(trade_plot, transparent=True, bbox_inches="tight")
plt.close(fig)


paths = []

# Slide 1
im = Image.new("RGB", (W, H), NAVY)
d = ImageDraw.Draw(im)
for y0 in range(H):
    t = y0 / H
    c1 = (11, 31, 58); c2 = (25, 56, 92)
    c = tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))
    d.line((0, y0, W, y0), fill=c)
d.polygon([(1390, 0), (1920, 0), (1920, 1080), (1540, 1080), (1280, 520)], fill="#7C174F")
d.polygon([(1540, 1080), (1920, 1080), (1920, 500)], fill="#B62A72")
text_box(d, (100, 105, 1350, 330), "Bellman-Guided Warm-Start Search\nfor LSTM Configuration in ECG Forecasting", 62, WHITE, True, spacing=1.08)
d.rectangle((104, 365, 940, 371), fill=TEAL)
text_box(d, (104, 405, 1280, 515), "A reproducible, leakage-controlled framework for\nBellman-guided LSTM configuration search", 34, "#DCE7F2")
text_box(d, (104, 610, 1300, 690), "Md. Ahadul Haque Suvo  •  Mohana Chowdhury", 31, WHITE, True)
text_box(d, (104, 690, 1250, 770), "Aviation and Aerospace University, Bangladesh", 28, "#DCE7F2")
rounded(d, (104, 830, 620, 925), "#FFFFFF", 18)
text_box(d, (130, 845, 595, 910), "Paper ID 93  |  Online presentation", 25, NAVY, True, valign="center")
text_box(d, (104, 966, 1250, 1025), "IEEE WIECON-ECE 2026  •  30–31 October 2026", 24, "#DCE7F2")
if logo_path.exists():
    rounded(d, (1480, 100, 1815, 405), WHITE, 24)
    paste_fit(im, logo_path, (1510, 130, 1785, 375), contain=True, radius=10)
paths.append(save_slide(im, 1))

# Slide 2
im, d = base_slide("Research opportunity and core contributions", 2)
rounded(d, (80, 190, 900, 870), PALE, 28)
text_box(d, (120, 225, 850, 285), "Research opportunity", 34, NAVY, True)
bullet_list(d, (120, 320, 850, 790), [
    "Sequential searches repeatedly train nearby LSTM configurations.",
    "Compatible checkpoints may preserve useful temporal representations.",
    "A compact state space enables transparent Bellman-guided search."
], 31, bullet_color=TEAL)
rounded(d, (960, 190, 1840, 870), "#FFF4F8", 28)
text_box(d, (1000, 225, 1785, 285), "Our methodological response", 34, MAGENTA, True)
bullet_list(d, (1000, 320, 1780, 790), [
    "A validation gate compares inherited and fresh branches fairly.",
    "Five controlled arms isolate controller, optimizer, reuse, and gate effects.",
    "Common final retraining removes inherited checkpoint age from test results."
], 31, bullet_color=MAGENTA)
rounded(d, (200, 900, 1720, 1000), NAVY, 20)
text_box(d, (245, 915, 1680, 985), "Goal: make sequential LSTM search auditable, leakage-controlled, and explicit about both predictive quality and computational cost.", 28, WHITE, True, align="center", valign="center")
paths.append(save_slide(im, 2))

# Slide 3
im, d = base_slide("Forecasting task and leakage controls", 3, "ECG5000 is used for one-step signal forecasting—not diagnosis or classification.")
rounded(d, (70, 195, 860, 820), PALE, 26)
paste_fit(im, Path(r"E:\RL_AAUB\ieee_paper\figures\ecg_sample.png"), (100, 235, 830, 650), contain=True)
text_box(d, (115, 670, 815, 790), "Input: 20 standardized amplitudes\nTarget: the next standardized amplitude", 29, NAVY, True, align="center")

x0, y0 = 950, 220
boxes = [
    ("5,000 ECG beats", "140 samples per trace"),
    ("Split traces first", "500 development / 4,500 official test"),
    ("Train-only scaling", "No validation/test statistics in preprocessing"),
    ("Window afterward", "20,000 train / 5,000 validation windows per seed"),
]
for i, (head, body) in enumerate(boxes):
    yy = y0 + i * 165
    rounded(d, (x0, yy, 1810, yy + 125), WHITE, 20, outline="#CAD5E2", width=3)
    d.ellipse((x0 + 22, yy + 38, x0 + 72, yy + 88), fill=TEAL if i < 3 else MAGENTA)
    text_box(d, (x0 + 92, yy + 17, 1780, yy + 58), head, 29, NAVY, True)
    text_box(d, (x0 + 92, yy + 65, 1780, yy + 108), body, 23, MUTED)
    if i < len(boxes) - 1:
        arrow(d, (x0 + 48, yy + 126), (x0 + 48, yy + 158), TEAL, 5, 12)
rounded(d, (110, 865, 1810, 985), "#EAF8F6", 20)
text_box(d, (150, 880, 1770, 970), "Official test data remain untouched until final evaluation. Class labels are used only for stratified splitting—not as inputs or targets.", 28, GREEN, True, align="center", valign="center")
paths.append(save_slide(im, 3))

# Slide 4
im, d = base_slide("An 18-state Bellman search", 4)
text_box(d, (85, 165, 720, 220), "Controller state", 31, NAVY, True)
rounded(d, (80, 225, 745, 440), PALE, 22)
text_box(d, (120, 250, 700, 320), "s = (H, L, D)", 43, MAGENTA, True, align="center")
text_box(d, (120, 330, 700, 415), "H ∈ {32, 64, 128}\nL ∈ {1, 2}   •   D ∈ {0, 0.2, 0.4}", 29, INK, align="center")
rounded(d, (80, 475, 745, 710), WHITE, 22, outline="#CAD5E2", width=3)
text_box(d, (120, 500, 700, 550), "Seven local actions", 31, NAVY, True, align="center")
text_box(d, (120, 570, 700, 680), "Increase / decrease one coordinate\nor preserve the current state", 28, MUTED, align="center")
rounded(d, (80, 760, 745, 920), NAVY, 22)
text_box(d, (110, 785, 715, 895), "18 states  ×  7 actions\n= 126 tabular Q-values", 34, WHITE, True, align="center", valign="center")

text_box(d, (830, 165, 1810, 220), "Bellman update", 31, NAVY, True)
rounded(d, (825, 225, 1840, 385), "#FFF4F8", 22)
text_box(d, (865, 255, 1800, 360), "Q(s,a) ← Q(s,a) + α [ r + γ max Q(s′,a′) − Q(s,a) ]", 31, MAGENTA, True, align="center", valign="center")
steps = [
    ("12 episodes", "finite search horizon"),
    ("3 epochs", "per candidate branch"),
    ("ε = 0.5", "explore / exploit"),
    ("α = 0.4, γ = 0.8", "learning / discount"),
]
for i, (v, lab) in enumerate(steps):
    xx = 825 + (i % 2) * 515
    yy = 430 + (i // 2) * 190
    rounded(d, (xx, yy, xx + 470, yy + 145), PALE, 20)
    text_box(d, (xx + 20, yy + 18, xx + 450, yy + 72), v, 34, NAVY, True, align="center")
    text_box(d, (xx + 20, yy + 82, xx + 450, yy + 128), lab, 24, MUTED, align="center")
rounded(d, (825, 830, 1840, 940), "#EAF8F6", 22)
text_box(d, (865, 845, 1800, 925), "Select minimum validation MSE → discard search weights → retrain from scratch (Adam, ≤50 epochs, patience 5)", 27, GREEN, True, align="center", valign="center")
paths.append(save_slide(im, 4))

# Slide 5
im, d = base_slide("Validation-gated checkpoint inheritance", 5, "A local counterfactual is evaluated whenever tensor shapes permit reuse.")
cx = [110, 410, 735, 1060, 1410]
labels = [
    ("Previous checkpoint", NAVY),
    ("Local action", TEAL),
    ("Candidate LSTM", NAVY2),
    ("Shapes match?", MAGENTA),
    ("Validation choice", GREEN),
]
for i, (lab, col) in enumerate(labels):
    rounded(d, (cx[i], 280, cx[i] + 250, 410), col, 22)
    text_box(d, (cx[i] + 15, 295, cx[i] + 235, 395), lab, 27, WHITE, True, align="center", valign="center")
    if i < len(labels) - 1:
        arrow(d, (cx[i] + 250, 345), (cx[i + 1] - 20, 345), TEAL, 7, 18)

rounded(d, (970, 510, 1320, 660), "#EAF8F6", 20, outline=GREEN, width=3)
text_box(d, (995, 530, 1295, 640), "YES\nInherited branch\n+ fresh branch", 27, GREEN, True, align="center", valign="center")
rounded(d, (1390, 510, 1740, 660), "#FFF1F0", 20, outline=RED, width=3)
text_box(d, (1415, 530, 1715, 640), "NO\nFresh branch only", 27, RED, True, align="center", valign="center")
arrow(d, (1185, 410), (1145, 500), GREEN, 6, 16)
arrow(d, (1235, 410), (1515, 500), RED, 6, 16)

rounded(d, (305, 755, 1605, 905), NAVY, 24)
text_box(d, (350, 775, 1560, 885), "Equal 3-epoch branch budgets → retain lower validation MSE → reward r = −MSE → Bellman update", 31, WHITE, True, align="center", valign="center")
arrow(d, (1145, 660), (850, 750), GREEN, 6, 16)
arrow(d, (1515, 660), (1060, 750), RED, 6, 16)
rounded(d, (260, 935, 1660, 1005), "#FFF8E8", 16)
text_box(d, (290, 943, 1630, 995), "Important: the gate is an empirical safeguard—not a proof against negative transfer—and it increases the optimization budget.", 25, "#7A4D00", True, align="center", valign="center")
paths.append(save_slide(im, 5))

# Slide 6
im, d = base_slide("Controlled five-arm experimental design", 6, "Five declared seeds: 11, 22, 33, 44, 55  •  common final training  •  95% Student-t intervals")
headers = ["Search arm", "Controller", "Search optimizer", "Reuse policy", "What it isolates"]
rows = [
    ("Primary", "Q-learning", "Adam", "Validation-gated", "Reference"),
    ("Controller ablation", "Random", "Adam", "Validation-gated", "Q vs random"),
    ("Optimizer ablation", "Q-learning", "SGD", "Validation-gated", "Adam vs SGD"),
    ("Reuse ablation", "Q-learning", "Adam", "Cold start", "Reuse effect"),
    ("Gate ablation", "Q-learning", "Adam", "Direct reuse", "Gate effect"),
]
x = [80, 470, 760, 1090, 1440, 1840]
y0 = 230
for i in range(len(headers)):
    d.rectangle((x[i], y0, x[i+1], y0+72), fill=NAVY)
    text_box(d, (x[i]+12, y0+8, x[i+1]-12, y0+66), headers[i], 23, WHITE, True, align="center", valign="center")
for r, row in enumerate(rows):
    yy = y0 + 72 + r * 112
    fill = "#F3F7FB" if r % 2 == 0 else WHITE
    if r == 0:
        fill = "#FFF1F7"
    for c, val in enumerate(row):
        d.rectangle((x[c], yy, x[c+1], yy+112), fill=fill, outline="#D5DEE8", width=2)
        text_box(d, (x[c]+12, yy+8, x[c+1]-12, yy+104), val, 23 if c else 24, MAGENTA if r == 0 else INK, bold=(c == 0 or r == 0), align="center", valign="center")
rounded(d, (180, 885, 1740, 995), "#EAF8F6", 20)
text_box(d, (220, 900, 1700, 980), "Every validation-selected architecture is reinitialized and trained under the same Adam/early-stopping protocol before one-time official test evaluation.", 28, GREEN, True, align="center", valign="center")
paths.append(save_slide(im, 6))

# Slide 7
im, d = base_slide("Consistent forecasting performance under controlled evaluation", 7, "Official ECG5000 test partition; mean ± 95% Student-t interval half-width across five seeds")
paste_fit(im, mse_plot, (90, 205, 1260, 860), contain=True)
rounded(d, (1290, 230, 1825, 480), "#EAF8F6", 24)
text_box(d, (1330, 260, 1785, 330), "Best numerical MSE", 28, GREEN, True, align="center")
text_box(d, (1330, 340, 1785, 445), "Q + Adam + cold start\n0.02288 ± 0.00092", 33, NAVY, True, align="center")
rounded(d, (1290, 525, 1825, 820), "#FFF4F8", 24)
text_box(d, (1330, 550, 1785, 620), "Primary gated-Q arm", 28, MAGENTA, True, align="center")
text_box(d, (1330, 635, 1785, 750), "MSE 0.02355 ± 0.00162\nR² 0.9616 ± 0.0026", 32, NAVY, True, align="center")
rounded(d, (160, 885, 1760, 990), NAVY, 22)
text_box(d, (205, 900, 1715, 975), "All five controlled variants retain strong predictive fit; the uncertainty-aware comparison supports a budget-conscious interpretation rather than a winner-take-all claim.", 29, WHITE, True, align="center", valign="center")
paths.append(save_slide(im, 7))

# Slide 8
im, d = base_slide("A transparent accuracy–compute trade-off", 8, "Update count is the more portable compute measure; CPU wall time is noisy on shared hardware.")
paste_fit(im, trade_plot, (80, 190, 1280, 850), contain=True)
rounded(d, (1300, 205, 1825, 455), "#EAF8F6", 22)
text_box(d, (1340, 235, 1785, 305), "Cold start", 32, GREEN, True, align="center")
text_box(d, (1340, 320, 1785, 420), "3,320 mean updates\nLowest mean MSE", 31, NAVY, True, align="center")
rounded(d, (1300, 490, 1825, 750), "#FFF8E8", 22)
text_box(d, (1340, 520, 1785, 595), "Validation gate", 32, "#7A4D00", True, align="center")
text_box(d, (1340, 610, 1785, 715), "+808 updates vs cold start\nin the primary arm", 30, NAVY, True, align="center")
rounded(d, (150, 875, 1770, 985), "#FFF4F8", 22)
text_box(d, (200, 890, 1720, 970), "Validation-gated inheritance provides an explicit safeguard against harmful transfer, with a measurable compute premium that practitioners can budget for.", 30, MAGENTA, True, align="center", valign="center")
paths.append(save_slide(im, 8))

# Slide 9
im, d = base_slide("Contribution, scope, and path to broader validation", 9)
rounded(d, (80, 190, 915, 825), "#EAF8F6", 28)
text_box(d, (120, 225, 875, 285), "What this study delivers", 36, GREEN, True)
bullet_list(d, (120, 325, 865, 780), [
    "Trace-disjoint development splitting and train-only normalization.",
    "Untouched official test evaluation after common-protocol retraining.",
    "Auditable five-seed ablation of controller, optimizer, reuse, and gate.",
    "Joint reporting of predictive uncertainty and optimization cost."
], 28, bullet_color=GREEN, gap=16)
rounded(d, (1000, 190, 1840, 825), "#FFF1F0", 28)
text_box(d, (1040, 225, 1800, 285), "Next validation frontier", 36, MAGENTA, True)
bullet_list(d, (1040, 325, 1795, 780), [
    "Larger paired-seed studies with matched gradient budgets.",
    "External multi-patient and preferably multi-lead ECG cohorts.",
    "Endpoint-matched modern forecasting and HPO baselines.",
    "Prospectively defined clinical endpoints before clinical interpretation."
], 28, bullet_color=MAGENTA, gap=16)
rounded(d, (180, 875, 1740, 995), NAVY, 22)
text_box(d, (225, 890, 1695, 980), "The central contribution is a reproducible search-and-evaluation framework whose conclusions remain calibrated to the available evidence.", 29, WHITE, True, align="center", valign="center")
paths.append(save_slide(im, 9))

# Slide 10
im = Image.new("RGB", (W, H), NAVY)
d = ImageDraw.Draw(im)
d.polygon([(0, 0), (620, 0), (380, 1080), (0, 1080)], fill=MAGENTA)
d.polygon([(0, 710), (520, 530), (380, 1080), (0, 1080)], fill="#BD2A75")
text_box(d, (570, 120, 1770, 230), "Take-home messages", 56, WHITE, True)
items = [
    ("01", "Bellman-guided search makes local LSTM decisions transparent."),
    ("02", "Validation-gated reuse makes transfer decisions auditable."),
    ("03", "Common retraining separates architecture quality from checkpoint age."),
    ("04", "Uncertainty and compute accounting enable evidence-based HPO design."),
]
for i, (num, txt) in enumerate(items):
    yy = 285 + i * 145
    d.ellipse((580, yy, 660, yy + 80), fill=TEAL if i < 3 else GOLD)
    text_box(d, (580, yy+4, 660, yy+76), num, 26, WHITE, True, align="center", valign="center")
    text_box(d, (700, yy+4, 1750, yy+82), txt, 31, WHITE, bold=(i == 3), valign="center")
text_box(d, (575, 895, 1770, 965), "Thank you  •  Questions?", 47, WHITE, True)
text_box(d, (575, 980, 1780, 1035), "suvo_23024006@aaub.edu.bd  |  Paper ID 93", 24, "#DCE7F2")
if logo_path.exists():
    rounded(d, (95, 100, 400, 375), WHITE, 24)
    paste_fit(im, logo_path, (125, 125, 370, 350), contain=True, radius=10)
paths.append(save_slide(im, 10))


# Create a presentation whose slides are exact full-bleed copies of the reviewed design.
prs = Presentation()
prs.slide_width = Inches(13.333333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]
for path in paths:
    slide = prs.slides.add_slide(blank)
    slide.shapes.add_picture(str(path), 0, 0, width=prs.slide_width, height=prs.slide_height)
if len(prs.slides) > len(paths):
    # Presentation() starts with zero slides for the default template, but keep this guard.
    while len(prs.slides) > len(paths):
        rid = prs.slides._sldIdLst[0].rId
        prs.part.drop_rel(rid)
        del prs.slides._sldIdLst[0]

pptx_path = OUT / "93_conference_presentation.pptx"
prs.save(pptx_path)

# Raster PDF matching the PPTX exactly.
rgb_slides = [Image.open(p).convert("RGB") for p in paths]
pdf_path = OUT / "93_conference_presentation.pdf"
rgb_slides[0].save(pdf_path, save_all=True, append_images=rgb_slides[1:], resolution=144.0, quality=92)

# Presenter script for a ~9-minute recording.
notes = """Paper 93 — 9-minute presentation guide

Slide 1 (0:00–0:35): Introduce the paper as a reproducible, leakage-controlled framework for Bellman-guided LSTM configuration search.
Slide 2 (0:35–1:20): Present the research opportunity and the three design responses: validation gating, controlled ablation, and common final retraining.
Slide 3 (1:20–2:15): Define the one-step forecasting task. Emphasize trace-first splitting, train-only scaling, and untouched official test evaluation.
Slide 4 (2:15–3:10): Describe the 18-state MDP, seven actions, Bellman update, 12 episodes, and common final retraining.
Slide 5 (3:10–4:05): Walk through the validation gate. Stress that it is empirical protection, not a theoretical guarantee, and that it costs extra updates.
Slide 6 (4:05–5:00): Explain the five one-factor-at-a-time arms and five declared seeds. Every selected architecture receives identical final training.
Slide 7 (5:00–6:15): Present the main result positively and accurately: every controlled variant retains strong predictive fit. Cold start is numerically best, while the intervals support a budget-aware interpretation.
Slide 8 (6:15–7:05): Discuss compute. The validation gate provides explicit protection against harmful transfer at a transparent premium of 808 updates versus cold start in the primary comparison.
Slide 9 (7:05–8:10): Emphasize what the study delivers, then position larger paired-seed, multi-patient, and endpoint-matched studies as the next validation frontier.
Slide 10 (8:10–8:50): Deliver the four takeaways and invite questions.

Keep the message confident but evidence-calibrated. Do not describe ECG5000 class labels as prediction targets or claim clinical validity, patient-level generalization, or statistically significant superiority.
"""
(OUT / "93_presentation_speaker_notes.txt").write_text(notes, encoding="utf-8")

# Contact sheet for rapid visual QA.
thumb_w, thumb_h = 480, 270
sheet = Image.new("RGB", (thumb_w * 2, thumb_h * 5), "#D7DEE8")
for i, path in enumerate(paths):
    thumb = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
    sheet.paste(thumb, ((i % 2) * thumb_w, (i // 2) * thumb_h))
sheet.save(ASSETS / "contact_sheet.png")

print(pptx_path)
print(pdf_path)
print(OUT / "93_presentation_speaker_notes.txt")
