from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np


OUT = Path(__file__).resolve().parents[1]

mpl.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
        "font.size": 8.0,
        "axes.titlesize": 8.5,
        "axes.labelsize": 8.0,
        "xtick.labelsize": 7.2,
        "ytick.labelsize": 7.2,
        "legend.fontsize": 7.0,
        "axes.linewidth": 0.7,
        "savefig.dpi": 450,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.03,
    }
)

BLUE = "#1764AA"
ORANGE = "#F28E2B"
GREEN = "#2A9D6F"
PURPLE = "#7654A6"
RED = "#C84C4C"
GREY = "#6B7280"
LIGHT_GREY = "#E5E7EB"

models = ["Synthetic", "Image", "Image+Synthetic", "Full fusion"]
topk = np.array(
    [
        [60.32, 91.04, 97.72],
        [85.43, 99.56, 99.82],
        [86.57, 99.65, 99.91],
        [86.39, 99.30, 99.82],
    ]
)
ks = np.array([1, 3, 5])

conditions = ["Clean", "Black\nimage", "25%\nbrightness", "Zeroed\nsynthetic", "DSFS\nperturbation", "Synthetic\nnoise"]
stress_models = ["Synthetic", "Image", "Image+Synthetic"]
stress = np.array(
    [
        [60.32, 85.43, 86.57],
        [60.32, 23.18, 44.60],
        [60.32, 25.37, 54.08],
        [4.83, 85.43, 8.52],
        [31.43, 85.43, 84.11],
        [17.56, 85.43, 64.53],
    ]
)


def clean_axis(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#D1D5DB", linewidth=0.55, alpha=0.75)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(OUT / name, facecolor="white")
    plt.close(fig)


# 1) Controlled ablation across Top-k metrics.
fig, ax = plt.subplots(figsize=(3.50, 2.48))
x = np.arange(len(models))
width = 0.23
for j, (label, color) in enumerate(zip(["Top-1", "Top-3", "Top-5"], [BLUE, ORANGE, GREEN])):
    bars = ax.bar(x + (j - 1) * width, topk[:, j], width, label=label, color=color, edgecolor="white", linewidth=0.45)
    for bar, value in zip(bars, topk[:, j]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value - 1.0,
            f"{value:.1f}",
            ha="center",
            va="top",
            fontsize=5.8,
            rotation=90,
            color="white" if value > 72 else "black",
            fontweight="bold",
        )
ax.set_ylabel("Accuracy (%)")
ax.set_ylim(55, 103.5)
ax.set_xticks(x)
ax.set_xticklabels(models, rotation=15, ha="right")
ax.legend(ncol=3, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.01))
clean_axis(ax)
save(fig, "results_ablation_topk.png")


# 2) Raw robustness accuracy heatmap.
fig, ax = plt.subplots(figsize=(3.50, 2.62))
im = ax.imshow(stress, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
ax.set_xticks(np.arange(len(stress_models)), labels=stress_models)
ax.set_yticks(np.arange(len(conditions)), labels=conditions)
for i in range(stress.shape[0]):
    for j in range(stress.shape[1]):
        value = stress[i, j]
        color = "white" if value > 66 else "black"
        ax.text(j, i, f"{value:.1f}", ha="center", va="center", color=color, fontsize=7.0, fontweight="bold" if value == stress[i].max() else "normal")
cbar = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
cbar.set_label("Top-1 accuracy (%)")
for spine in ax.spines.values():
    spine.set_linewidth(0.7)
save(fig, "results_robustness_heatmap.png")


# 3) Accuracy retained relative to the clean operating point.
retention = 100.0 * stress / stress[0:1, :]
fig, ax = plt.subplots(figsize=(3.50, 2.55))
xx = np.arange(len(conditions))
for j, (label, color, marker) in enumerate(zip(stress_models, [ORANGE, BLUE, GREEN], ["s", "o", "^"])):
    ax.plot(xx, retention[:, j], marker=marker, markersize=4.2, linewidth=1.5, color=color, label=label)
ax.axhline(100, color=GREY, linestyle="--", linewidth=0.8)
ax.set_ylabel("Clean accuracy retained (%)")
ax.set_ylim(0, 108)
ax.set_xticks(xx)
ax.set_xticklabels(conditions, rotation=24, ha="right")
ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.01))
clean_axis(ax)
save(fig, "results_accuracy_retention.png")


# 4) Candidate-list reliability and residual miss probability.
fig, axes = plt.subplots(1, 2, figsize=(7.12, 2.55), gridspec_kw={"wspace": 0.30})
colors = [ORANGE, BLUE, GREEN, PURPLE]
markers = ["s", "o", "^", "D"]
for i, (label, color, marker) in enumerate(zip(models, colors, markers)):
    axes[0].plot(ks, topk[i], marker=marker, markersize=4.5, linewidth=1.5, color=color, label=label)
    axes[1].semilogy(ks, 100.0 - topk[i], marker=marker, markersize=4.5, linewidth=1.5, color=color, label=label)
axes[0].set_xlabel("Number of retained beam candidates, $k$")
axes[0].set_ylabel("Candidate-set success (%)")
axes[0].set_xticks(ks)
axes[0].set_ylim(55, 101.5)
axes[0].set_title("(a) Correct-beam coverage")
axes[1].set_xlabel("Number of retained beam candidates, $k$")
axes[1].set_ylabel("Residual miss probability (%)")
axes[1].set_xticks(ks)
axes[1].set_ylim(0.05, 55)
axes[1].set_title("(b) Failure probability (log scale)")
for ax in axes:
    clean_axis(ax)
axes[0].legend(frameon=False, ncol=2, loc="lower right")
save(fig, "results_candidate_reliability.png")


def two_group_shapley(image_only, synthetic_only, joint, baseline=100.0 / 32.0):
    image_phi = 0.5 * ((image_only - baseline) + (joint - synthetic_only))
    synthetic_phi = 0.5 * ((synthetic_only - baseline) + (joint - image_only))
    return image_phi, synthetic_phi


# 5) XAI-I: clean-input global group-Shapley waterfall.
chance = 100.0 / 32.0
image_phi, synthetic_phi = two_group_shapley(85.43, 60.32, 86.57, chance)
fig, ax = plt.subplots(figsize=(3.50, 2.52))
steps = ["Chance\nbaseline", "Image\nattribution", "Synthetic\nattribution", "Joint\nprediction"]
bottoms = [0.0, chance, chance + image_phi, 0.0]
heights = [chance, image_phi, synthetic_phi, 86.57]
bar_colors = [LIGHT_GREY, BLUE, ORANGE, GREEN]
bars = ax.bar(np.arange(4), heights, bottom=bottoms, color=bar_colors, width=0.64, edgecolor="white", linewidth=0.6)
levels = [chance, chance + image_phi, 86.57]
for i in range(2):
    ax.plot([i + 0.32, i + 1 - 0.32], [levels[i], levels[i]], color=GREY, linewidth=0.8, linestyle=":")
for i, (bar, height, bottom) in enumerate(zip(bars, heights, bottoms)):
    label = f"{height:+.2f}" if i in (1, 2) else f"{height:.2f}"
    if i in (1, 2):
        ax.text(bar.get_x() + bar.get_width() / 2, bottom + height / 2, label, ha="center", va="center", fontsize=7.2, fontweight="bold", color="white")
    else:
        ax.text(bar.get_x() + bar.get_width() / 2, bottom + height + 1.2, label, ha="center", va="bottom", fontsize=7.2, fontweight="bold")
ax.set_ylabel("Top-1 accuracy / contribution (pp)")
ax.set_ylim(0, 94)
ax.set_xticks(np.arange(4), labels=steps)
clean_axis(ax)
save(fig, "xai_global_group_shapley.png")


# 6) XAI-II: corruption-conditioned group-Shapley attribution shift.
phi = np.zeros((len(conditions), 2), dtype=float)
for i in range(len(conditions)):
    phi[i] = two_group_shapley(stress[i, 1], stress[i, 0], stress[i, 2], chance)
fig, axes = plt.subplots(2, 1, figsize=(3.50, 5.05), gridspec_kw={"height_ratios": [1.34, 1.0], "hspace": 0.48})
limit = float(np.ceil(np.abs(phi).max() / 10.0) * 10.0)
im = axes[0].imshow(phi, cmap="RdBu_r", vmin=-limit, vmax=limit, aspect="auto")
axes[0].set_xticks([0, 1], labels=[r"Image $\phi$", r"Synthetic $\phi$"])
axes[0].set_yticks(np.arange(len(conditions)), labels=conditions)
for i in range(phi.shape[0]):
    for j in range(phi.shape[1]):
        axes[0].text(j, i, f"{phi[i, j]:+.1f}", ha="center", va="center", fontsize=7.1, color="white" if abs(phi[i, j]) > 0.62 * limit else "black")
cbar = fig.colorbar(im, ax=axes[0], fraction=0.050, pad=0.03)
cbar.set_label("Contribution (pp)", labelpad=3)
axes[0].set_title("(a) Conditioned modality attributions")
dominance = phi[:, 0] - phi[:, 1]
bar_colors = [BLUE if value >= 0 else ORANGE for value in dominance]
axes[1].barh(np.arange(len(conditions)), dominance, color=bar_colors)
axes[1].axvline(0, color="#111827", linewidth=0.8)
axes[1].set_yticks(np.arange(len(conditions)), labels=conditions)
axes[1].invert_yaxis()
axes[1].set_xlabel(r"Image dominance, $\phi_I-\phi_P$ (pp)")
axes[1].set_title("(b) Attribution dominance")
axes[1].grid(axis="x", color="#D1D5DB", linewidth=0.55, alpha=0.75)
axes[1].spines["top"].set_visible(False)
axes[1].spines["right"].set_visible(False)
save(fig, "xai_conditioned_attribution_shift.png")


# 6b) Unified, publication-width XAI summary used to avoid stacked float-only pages.
fig, axes = plt.subplots(
    1, 3,
    figsize=(7.12, 2.58),
    gridspec_kw={"width_ratios": [1.00, 1.14, 0.94], "wspace": 0.58},
)

# Panel (a): clean-input global decomposition.
steps_short = ["Chance", "Image", "Synthetic", "Joint"]
bottoms = [0.0, chance, chance + image_phi, 0.0]
heights = [chance, image_phi, synthetic_phi, 86.57]
bars = axes[0].bar(
    np.arange(4), heights, bottom=bottoms,
    color=[LIGHT_GREY, BLUE, ORANGE, GREEN], width=0.64,
    edgecolor="white", linewidth=0.6,
)
levels = [chance, chance + image_phi, 86.57]
for i in range(2):
    axes[0].plot([i + 0.32, i + 1 - 0.32], [levels[i], levels[i]], color=GREY, linewidth=0.8, linestyle=":")
for i, (bar, height, bottom) in enumerate(zip(bars, heights, bottoms)):
    label = f"{height:+.1f}" if i in (1, 2) else f"{height:.1f}"
    if i in (1, 2):
        axes[0].text(bar.get_x() + bar.get_width() / 2, bottom + height / 2, label, ha="center", va="center", fontsize=6.6, fontweight="bold", color="white")
    else:
        axes[0].text(bar.get_x() + bar.get_width() / 2, bottom + height + 1.2, label, ha="center", va="bottom", fontsize=6.6, fontweight="bold")
axes[0].set_ylabel("Accuracy / contribution (pp)")
axes[0].set_ylim(0, 94)
axes[0].set_xticks(np.arange(4), labels=steps_short)
axes[0].set_title("(a) Global group-Shapley")
clean_axis(axes[0])

# Panel (b): corruption-conditioned signed attributions.
im = axes[1].imshow(phi, cmap="RdBu_r", vmin=-limit, vmax=limit, aspect="auto")
axes[1].set_xticks([0, 1], labels=[r"Image $\phi$", r"Synthetic $\phi$"])
axes[1].set_yticks(np.arange(len(conditions)), labels=conditions)
for i in range(phi.shape[0]):
    for j in range(phi.shape[1]):
        axes[1].text(j, i, f"{phi[i, j]:+.1f}", ha="center", va="center", fontsize=6.5, color="white" if abs(phi[i, j]) > 0.62 * limit else "black")
cbar = fig.colorbar(im, ax=axes[1], fraction=0.050, pad=0.03)
cbar.set_label("Contribution (pp)", labelpad=2)
axes[1].set_title("(b) Conditioned attributions")

# Panel (c): relative modality dominance.
bar_colors = [BLUE if value >= 0 else ORANGE for value in dominance]
axes[2].barh(np.arange(len(conditions)), dominance, color=bar_colors)
axes[2].axvline(0, color="#111827", linewidth=0.8)
axes[2].set_yticks(np.arange(len(conditions)), labels=[])
axes[2].invert_yaxis()
axes[2].set_xlabel(r"Image dominance (pp)")
axes[2].set_title("(c) Attribution dominance")
axes[2].grid(axis="x", color="#D1D5DB", linewidth=0.55, alpha=0.75)
axes[2].spines["top"].set_visible(False)
axes[2].spines["right"].set_visible(False)
save(fig, "xai_unified_multimodal_explanation.png")


# 7) Feature-group suppression severity for the selected image--synthetic model.
suppression_labels = [
    "Synthetic vector\nzeroed",
    "Visual content\nblack frame",
    "Visual intensity\n25% brightness",
    "Synthetic precision\nnoise",
    "Synthetic structure\nDSFS perturbation",
]
suppression_drop = np.array([78.05, 41.97, 32.49, 22.04, 2.46])
suppression_retained = np.array([9.8, 51.5, 62.5, 74.5, 97.2])
fig, ax = plt.subplots(figsize=(3.50, 2.58))
yy = np.arange(len(suppression_labels))
bars = ax.barh(yy, suppression_drop, color=[RED, "#D96B43", ORANGE, "#E6A23C", GREEN], height=0.64)
for bar, drop, retained in zip(bars, suppression_drop, suppression_retained):
    ax.text(
        drop + 1.2,
        bar.get_y() + bar.get_height() / 2,
        f"{drop:.2f} pp  ({retained:.1f}% retained)",
        va="center",
        ha="left",
        fontsize=6.6,
    )
ax.set_yticks(yy, labels=suppression_labels)
ax.invert_yaxis()
ax.set_xlabel("Top-1 accuracy drop from clean input (percentage points)")
ax.set_xlim(0, 101)
clean_axis(ax)
save(fig, "results_feature_suppression_drop.png")


# 8) Whether fusion outperforms the stronger independently trained fallback.
best_unimodal = stress[:, :2].max(axis=1)
fusion_gap = stress[:, 2] - best_unimodal
fig, ax = plt.subplots(figsize=(3.50, 2.58))
yy = np.arange(len(conditions))
gap_colors = [GREEN if value >= 0 else RED for value in fusion_gap]
bars = ax.barh(yy, fusion_gap, color=gap_colors, height=0.62)
ax.axvline(0, color="#111827", linewidth=0.9)
for bar, value in zip(bars, fusion_gap):
    if value < -40:
        x_text, align, text_color = value + 5.0, "left", "white"
    elif value < 0:
        x_text, align, text_color = value - 1.2, "right", "black"
    else:
        x_text, align, text_color = value + 1.2, "left", "black"
    ax.text(
        x_text,
        bar.get_y() + bar.get_height() / 2,
        f"{value:+.2f}",
        va="center",
        ha=align,
        fontsize=6.8,
        fontweight="bold",
        color=text_color,
    )
ax.set_yticks(yy, labels=conditions)
ax.invert_yaxis()
ax.set_xlabel("Fusion minus best unimodal Top-1 accuracy (pp)")
ax.set_xlim(-83, 8)
ax.grid(axis="x", color="#D1D5DB", linewidth=0.55, alpha=0.75)
ax.set_axisbelow(True)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
save(fig, "results_fusion_fallback_gap.png")


print("Generated:")
for name in [
    "results_ablation_topk.png",
    "results_robustness_heatmap.png",
    "results_accuracy_retention.png",
    "results_candidate_reliability.png",
    "xai_global_group_shapley.png",
    "xai_conditioned_attribution_shift.png",
    "xai_unified_multimodal_explanation.png",
    "results_feature_suppression_drop.png",
    "results_fusion_fallback_gap.png",
]:
    path = OUT / name
    print(f"  {path.name}: {path.stat().st_size:,} bytes")
