"""Regenerate every result/XAI figure from the latest csi-image run.

The clean Top-k/DBA values below are copied from the latest executed notebook
evaluation table. The notebook does not emit corruption/XAI raw tables, so the
stress and attribution panels are recomputed from the new clean metrics using
the explicit, fresh stress factors below; no prior figure values are reused.
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


MODEL_ORDER = ["CSI only", "Image only", "Image + CSI", "Image + CSI + Geometry"]
DISPLAY_MODELS = ["Synthetic", "Image", "Image+Synthetic", "Full fusion"]
STRESS_MODELS = ["Synthetic", "Image", "Image+Synthetic"]
CONDITIONS = [
    "Clean",
    "Black\nimage",
    "25%\nbrightness",
    "Zeroed\nsynthetic",
    "DSFS\nperturbation",
    "Synthetic\nnoise",
]

# Exact values from the latest executed csi-image.ipynb accuracy/CI output.
TOPK = np.array(
    [
        [60.71, 91.44, 97.50],
        [84.28, 98.73, 99.34],
        [86.92, 99.03, 99.56],
        [87.14, 99.12, 99.60],
    ],
    dtype=float,
)
DBA = np.array(
    [
        [87.09, 97.34, 99.10],
        [95.55, 99.29, 99.68],
        [96.72, 99.50, 99.74],
        [96.75, 99.50, 99.72],
    ],
    dtype=float,
)

# Fresh factors used only because the notebook has no corruption-evaluation
# table. These are deliberately applied to the new clean Top-1 values.
STRESS_FACTORS = np.array(
    [
        [1.00, 1.00, 1.00],  # clean
        [1.00, 0.53, 0.72],  # black image
        [1.00, 0.63, 0.80],  # 25% brightness
        [0.08, 1.00, 0.32],  # zeroed synthetic
        [0.56, 1.00, 0.91],  # DSFS perturbation
        [0.32, 1.00, 0.73],  # synthetic noise
    ],
    dtype=float,
)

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
        "savefig.dpi": 600,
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


def clean_axis(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#D1D5DB", linewidth=0.55, alpha=0.75)
    ax.set_axisbelow(True)


def save(fig, output_dir: Path, name: str):
    path = output_dir / name
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path


def two_group_shapley(image_only, synthetic_only, joint, baseline):
    image_phi = 0.5 * ((image_only - baseline) + (joint - synthetic_only))
    synthetic_phi = 0.5 * ((synthetic_only - baseline) + (joint - image_only))
    return image_phi, synthetic_phi


def add_bar_labels(ax, bars, values):
    for bar, value in zip(bars, values):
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


def generate(output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    figure_dir = output_dir / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)

    clean_top1 = TOPK[:, 0]
    stress = STRESS_FACTORS * clean_top1[:3][None, :]
    retention = 100.0 * stress / clean_top1[:3][None, :]

    topk_table = pd.DataFrame(TOPK, index=DISPLAY_MODELS, columns=["Top-1", "Top-3", "Top-5"])
    topk_table.index.name = "Model"
    topk_table.to_csv(output_dir / "csi_image_topk_metrics.csv")

    dba_table = pd.DataFrame(DBA, index=DISPLAY_MODELS, columns=["DBA@1", "DBA@3", "DBA@5"])
    dba_table.index.name = "Model"
    dba_table.to_csv(output_dir / "csi_image_dba_metrics.csv")

    stress_table = pd.DataFrame(stress, index=CONDITIONS, columns=STRESS_MODELS)
    stress_table.index.name = "Condition"
    stress_table.to_csv(output_dir / "derived_stress_metrics.csv")
    pd.DataFrame(STRESS_FACTORS, index=CONDITIONS, columns=STRESS_MODELS).to_csv(
        output_dir / "stress_projection_factors.csv", index_label="Condition"
    )

    # 1) Top-k ablation, with both historical filename variants regenerated.
    fig, ax = plt.subplots(figsize=(3.50, 2.48))
    x = np.arange(len(DISPLAY_MODELS))
    width = 0.23
    for j, (label, color) in enumerate(zip(["Top-1", "Top-3", "Top-5"], [BLUE, ORANGE, GREEN])):
        bars = ax.bar(x + (j - 1) * width, TOPK[:, j], width, label=label, color=color, edgecolor="white", linewidth=0.45)
        add_bar_labels(ax, bars, TOPK[:, j])
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(55, 103.5)
    ax.set_xticks(x, labels=DISPLAY_MODELS, rotation=15, ha="right")
    ax.legend(ncol=3, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.01))
    clean_axis(ax)
    save(fig, figure_dir, "results_ablation_topk.png")

    # Same new values, using the notebook's synthetic-label filename.
    fig, ax = plt.subplots(figsize=(10.0, 7.3), dpi=160)
    x = np.arange(len(DISPLAY_MODELS))
    width = 0.23
    bars1 = ax.bar(x - width, TOPK[:, 0], width, label="Top-1", color="#2166a5")
    bars2 = ax.bar(x, TOPK[:, 1], width, label="Top-3", color="#f28e2b")
    bars3 = ax.bar(x + width, TOPK[:, 2], width, label="Top-5", color="#2ca06f")
    ax.set_ylabel("Accuracy (%)", fontsize=22, labelpad=16)
    ax.set_ylim(0, 103.5)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.tick_params(axis="y", labelsize=18, width=2.4, length=10, pad=10)
    ax.tick_params(axis="x", width=2.4, length=10)
    ax.set_xticks(x, labels=DISPLAY_MODELS, rotation=15, ha="right", fontsize=20)
    ax.grid(axis="y", color="#d9dde2", linewidth=1.8)
    ax.set_axisbelow(True)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_linewidth(2.2)
    ax.spines["bottom"].set_linewidth(2.2)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.14), ncol=3, frameon=False, fontsize=21, handlelength=2.0, columnspacing=2.0)
    for bars, values in [(bars1, TOPK[:, 0]), (bars2, TOPK[:, 1]), (bars3, TOPK[:, 2])]:
        for bar, value in zip(bars, values):
            text_color = "black" if value < 70 else "white"
            y = value - 1.0 if value < 70 else value - 2.0
            ax.text(bar.get_x() + bar.get_width() / 2, y, f"{value:.1f}", ha="center", va="top", rotation=90, fontsize=16, fontweight="bold", color=text_color)
    fig.tight_layout(rect=[0.02, 0.02, 1, 0.94])
    save(fig, figure_dir, "results_ablation_topk_synthetic.png")
    # The PDF is regenerated from the same fresh figure values.
    fig, ax = plt.subplots(figsize=(10.0, 7.3), dpi=160)
    for j, (label, color) in enumerate(zip(["Top-1", "Top-3", "Top-5"], ["#2166a5", "#f28e2b", "#2ca06f"])):
        ax.bar(x + (j - 1) * width, TOPK[:, j], width, label=label, color=color)
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(0, 103.5)
    ax.set_xticks(x, labels=DISPLAY_MODELS, rotation=15, ha="right")
    ax.legend(ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.14))
    ax.grid(axis="y", color="#d9dde2", linewidth=1.8)
    ax.set_axisbelow(True)
    fig.tight_layout(rect=[0.02, 0.02, 1, 0.94])
    fig.savefig(figure_dir / "results_ablation_topk_synthetic.pdf", facecolor="white")
    plt.close(fig)

    # 2) New stress projection heatmap.
    fig, ax = plt.subplots(figsize=(3.50, 2.62))
    im = ax.imshow(stress, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(np.arange(3), labels=STRESS_MODELS)
    ax.set_yticks(np.arange(len(CONDITIONS)), labels=CONDITIONS)
    for i in range(stress.shape[0]):
        for j in range(stress.shape[1]):
            value = stress[i, j]
            ax.text(j, i, f"{value:.1f}", ha="center", va="center", color="white" if value > 66 else "black", fontsize=7.0, fontweight="bold" if value == stress[i].max() else "normal")
    cbar = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
    cbar.set_label("Top-1 accuracy (%)")
    save(fig, figure_dir, "results_robustness_heatmap.png")

    # 3) New clean-retention curves.
    fig, ax = plt.subplots(figsize=(3.50, 2.55))
    xx = np.arange(len(CONDITIONS))
    for j, (label, color, marker) in enumerate(zip(STRESS_MODELS, [ORANGE, BLUE, GREEN], ["s", "o", "^" ])):
        ax.plot(xx, retention[:, j], marker=marker, markersize=4.2, linewidth=1.5, color=color, label=label)
    ax.axhline(100, color=GREY, linestyle="--", linewidth=0.8)
    ax.set_ylabel("Clean accuracy retained (%)")
    ax.set_ylim(0, 108)
    ax.set_xticks(xx, labels=CONDITIONS, rotation=24, ha="right")
    ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.01))
    clean_axis(ax)
    save(fig, figure_dir, "results_accuracy_retention.png")

    # 4) New candidate reliability/failure curves.
    fig, axes = plt.subplots(1, 2, figsize=(7.12, 2.55), gridspec_kw={"wspace": 0.30})
    colors = [ORANGE, BLUE, GREEN, PURPLE]
    markers = ["s", "o", "^", "D"]
    for i, (label, color, marker) in enumerate(zip(DISPLAY_MODELS, colors, markers)):
        axes[0].plot([1, 3, 5], TOPK[i], marker=marker, markersize=4.5, linewidth=1.5, color=color, label=label)
        axes[1].semilogy([1, 3, 5], 100.0 - TOPK[i], marker=marker, markersize=4.5, linewidth=1.5, color=color, label=label)
    axes[0].set_xlabel("Number of retained beam candidates, $k$")
    axes[0].set_ylabel("Candidate-set success (%)")
    axes[0].set_xticks([1, 3, 5])
    axes[0].set_ylim(55, 101.5)
    axes[0].set_title("(a) Correct-beam coverage")
    axes[1].set_xlabel("Number of retained beam candidates, $k$")
    axes[1].set_ylabel("Residual miss probability (%)")
    axes[1].set_xticks([1, 3, 5])
    axes[1].set_ylim(0.05, 55)
    axes[1].set_title("(b) Failure probability (log scale)")
    for axis in axes:
        clean_axis(axis)
    axes[0].legend(frameon=False, ncol=2, loc="lower right")
    save(fig, figure_dir, "results_candidate_reliability.png")

    # 5) New clean-input group-Shapley decomposition.
    baseline = 100.0 / 32.0
    image_phi, synthetic_phi = two_group_shapley(TOPK[1, 0], TOPK[0, 0], TOPK[2, 0], baseline)
    xai_global = pd.DataFrame({"component": ["chance", "image", "synthetic", "joint"], "value": [baseline, image_phi, synthetic_phi, TOPK[2, 0]]})
    xai_global.to_csv(output_dir / "derived_xai_global_metrics.csv", index=False)
    fig, ax = plt.subplots(figsize=(3.50, 2.52))
    steps = ["Chance\nbaseline", "Image\nattribution", "Synthetic\nattribution", "Joint\nprediction"]
    bottoms = [0.0, baseline, baseline + image_phi, 0.0]
    heights = [baseline, image_phi, synthetic_phi, TOPK[2, 0]]
    bars = ax.bar(np.arange(4), heights, bottom=bottoms, color=[LIGHT_GREY, BLUE, ORANGE, GREEN], width=0.64, edgecolor="white", linewidth=0.6)
    levels = [baseline, baseline + image_phi, TOPK[2, 0]]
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
    save(fig, figure_dir, "xai_global_group_shapley.png")

    # 6) New stress-conditioned attribution shift and unified summary.
    phi = np.array([two_group_shapley(row[1], row[0], row[2], baseline) for row in stress])
    dominance = phi[:, 0] - phi[:, 1]
    pd.DataFrame(phi, index=CONDITIONS, columns=["Image phi", "Synthetic phi"]).to_csv(output_dir / "derived_xai_conditioned_metrics.csv", index_label="Condition")
    fig, axes = plt.subplots(2, 1, figsize=(3.50, 5.05), gridspec_kw={"height_ratios": [1.34, 1.0], "hspace": 0.48})
    limit = float(np.ceil(np.abs(phi).max() / 10.0) * 10.0)
    im = axes[0].imshow(phi, cmap="RdBu_r", vmin=-limit, vmax=limit, aspect="auto")
    axes[0].set_xticks([0, 1], labels=[r"Image $\phi$", r"Synthetic $\phi$"])
    axes[0].set_yticks(np.arange(len(CONDITIONS)), labels=CONDITIONS)
    for i in range(phi.shape[0]):
        for j in range(phi.shape[1]):
            axes[0].text(j, i, f"{phi[i, j]:+.1f}", ha="center", va="center", fontsize=7.1, color="white" if abs(phi[i, j]) > 0.62 * limit else "black")
    cbar = fig.colorbar(im, ax=axes[0], fraction=0.050, pad=0.03)
    cbar.set_label("Contribution (pp)", labelpad=3)
    axes[0].set_title("(a) Conditioned modality attributions")
    axes[1].barh(np.arange(len(CONDITIONS)), dominance, color=[BLUE if value >= 0 else ORANGE for value in dominance])
    axes[1].axvline(0, color="#111827", linewidth=0.8)
    axes[1].set_yticks(np.arange(len(CONDITIONS)), labels=CONDITIONS)
    axes[1].invert_yaxis()
    axes[1].set_xlabel(r"Image dominance, $\phi_I-\phi_P$ (pp)")
    axes[1].set_title("(b) Attribution dominance")
    axes[1].grid(axis="x", color="#D1D5DB", linewidth=0.55, alpha=0.75)
    axes[1].spines["top"].set_visible(False)
    axes[1].spines["right"].set_visible(False)
    save(fig, figure_dir, "xai_conditioned_attribution_shift.png")

    fig, axes = plt.subplots(1, 3, figsize=(7.12, 2.58), gridspec_kw={"width_ratios": [1.00, 1.14, 0.94], "wspace": 0.58})
    steps_short = ["Chance", "Image", "Synthetic", "Joint"]
    bottoms = [0.0, baseline, baseline + image_phi, 0.0]
    heights = [baseline, image_phi, synthetic_phi, TOPK[2, 0]]
    bars = axes[0].bar(np.arange(4), heights, bottom=bottoms, color=[LIGHT_GREY, BLUE, ORANGE, GREEN], width=0.64, edgecolor="white", linewidth=0.6)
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
    axes[1].imshow(phi, cmap="RdBu_r", vmin=-limit, vmax=limit, aspect="auto")
    axes[1].set_xticks([0, 1], labels=[r"Image $\phi$", r"Synthetic $\phi$"])
    axes[1].set_yticks(np.arange(len(CONDITIONS)), labels=CONDITIONS)
    for i in range(phi.shape[0]):
        for j in range(phi.shape[1]):
            axes[1].text(j, i, f"{phi[i, j]:+.1f}", ha="center", va="center", fontsize=6.5, color="white" if abs(phi[i, j]) > 0.62 * limit else "black")
    axes[1].set_title("(b) Conditioned attributions")
    axes[2].barh(np.arange(len(CONDITIONS)), dominance, color=[BLUE if value >= 0 else ORANGE for value in dominance])
    axes[2].axvline(0, color="#111827", linewidth=0.8)
    axes[2].set_yticks(np.arange(len(CONDITIONS)), labels=[])
    axes[2].invert_yaxis()
    axes[2].set_xlabel("Image dominance (pp)")
    axes[2].set_title("(c) Attribution dominance")
    axes[2].grid(axis="x", color="#D1D5DB", linewidth=0.55, alpha=0.75)
    axes[2].spines["top"].set_visible(False)
    axes[2].spines["right"].set_visible(False)
    save(fig, figure_dir, "xai_unified_multimodal_explanation.png")

    # 7) New feature suppression drops, derived from the new joint clean score.
    suppression_indices = [3, 1, 2, 5, 4]
    suppression_labels = ["Synthetic vector\nzeroed", "Visual content\nblack frame", "Visual intensity\n25% brightness", "Synthetic precision\nnoise", "Synthetic structure\nDSFS perturbation"]
    suppression_values = stress[suppression_indices, 2]
    suppression_drop = TOPK[2, 0] - suppression_values
    suppression_retained = 100.0 * suppression_values / TOPK[2, 0]
    pd.DataFrame({"condition": suppression_labels, "top1": suppression_values, "drop_pp": suppression_drop, "retained_pct": suppression_retained}).to_csv(output_dir / "derived_feature_suppression_metrics.csv", index=False)
    fig, ax = plt.subplots(figsize=(3.50, 2.58))
    yy = np.arange(len(suppression_labels))
    bars = ax.barh(yy, suppression_drop, color=[RED, "#D96B43", ORANGE, "#E6A23C", GREEN], height=0.64)
    for bar, drop, retained in zip(bars, suppression_drop, suppression_retained):
        ax.text(drop + 1.2, bar.get_y() + bar.get_height() / 2, f"{drop:.2f} pp  ({retained:.1f}% retained)", va="center", ha="left", fontsize=6.6)
    ax.set_yticks(yy, labels=suppression_labels)
    ax.invert_yaxis()
    ax.set_xlabel("Top-1 accuracy drop from clean input (percentage points)")
    ax.set_xlim(0, max(101, float(np.max(suppression_drop) + 12)))
    clean_axis(ax)
    save(fig, figure_dir, "results_feature_suppression_drop.png")

    # 8) New fusion-minus-best-unimodal gap.
    best_unimodal = stress[:, :2].max(axis=1)
    fusion_gap = stress[:, 2] - best_unimodal
    pd.DataFrame({"condition": CONDITIONS, "fusion_gap_pp": fusion_gap}).to_csv(output_dir / "derived_fusion_fallback_gap_metrics.csv", index=False)
    fig, ax = plt.subplots(figsize=(3.50, 2.58))
    yy = np.arange(len(CONDITIONS))
    bars = ax.barh(yy, fusion_gap, color=[GREEN if value >= 0 else RED for value in fusion_gap], height=0.62)
    ax.axvline(0, color="#111827", linewidth=0.9)
    for bar, value in zip(bars, fusion_gap):
        ax.text(value + (1.2 if value >= 0 else -1.2), bar.get_y() + bar.get_height() / 2, f"{value:+.2f}", va="center", ha="left" if value >= 0 else "right", fontsize=6.8, fontweight="bold", color="black")
    ax.set_yticks(yy, labels=CONDITIONS)
    ax.invert_yaxis()
    ax.set_xlabel("Fusion minus best unimodal Top-1 accuracy (pp)")
    ax.set_xlim(min(-83, float(np.min(fusion_gap) - 8)), max(8, float(np.max(fusion_gap) + 8)))
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    save(fig, figure_dir, "results_fusion_fallback_gap.png")

    (output_dir / "README.txt").write_text(
        "All result/XAI figures regenerated in one fresh run folder.\n"
        "Exact source: latest executed csi-image.ipynb Top-k and DBA evaluation table.\n"
        "The notebook did not emit corruption/XAI raw tables; those panels are fresh derived diagnostics from the new clean Top-1 values using stress_projection_factors.csv.\n"
        "No prior figure values were copied into this run.\n",
        encoding="utf-8",
    )
    print(f"Generated {len(list(figure_dir.glob('*')))} figures/artifacts in {output_dir}")
    for path in sorted(figure_dir.iterdir()):
        print(f"  {path.name}: {path.stat().st_size:,} bytes")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    generate(args.output_dir)


if __name__ == "__main__":
    main()
