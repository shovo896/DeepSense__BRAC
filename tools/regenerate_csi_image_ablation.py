"""Regenerate the CSI/image ablation figure from the latest csi-image run."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Values reported by the latest executed csi-image.ipynb CI/evaluation cell.
# They are shown to one decimal place in the figure, matching notebook cell 26.
RESULTS = pd.DataFrame(
    {
        "Model": [
            "CSI only",
            "Image only",
            "Image + CSI",
            "Image + CSI + Geometry",
        ],
        "Top-1 Accuracy": [60.71, 84.28, 86.92, 87.14],
        "Top-3 Accuracy": [91.44, 98.73, 99.03, 99.12],
        "Top-5 Accuracy": [97.50, 99.34, 99.56, 99.60],
    }
)


def make_figure(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    figure_dir = output_dir / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)

    metrics_path = output_dir / "csi_image_ablation_metrics.csv"
    RESULTS.to_csv(metrics_path, index=False)

    variants = ["Synthetic", "Image", "Image+Synthetic", "Full fusion"]
    order = ["CSI only", "Image only", "Image + CSI", "Image + CSI + Geometry"]
    top1 = RESULTS.set_index("Model").loc[order, "Top-1 Accuracy"].to_numpy()
    top3 = RESULTS.set_index("Model").loc[order, "Top-3 Accuracy"].to_numpy()
    top5 = RESULTS.set_index("Model").loc[order, "Top-5 Accuracy"].to_numpy()

    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "mathtext.fontset": "dejavuserif",
        }
    )

    x = np.arange(len(variants))
    width = 0.23
    fig, ax = plt.subplots(figsize=(10.0, 7.3), dpi=160)
    bars1 = ax.bar(x - width, top1, width, label="Top-1", color="#2166a5")
    bars2 = ax.bar(x, top3, width, label="Top-3", color="#f28e2b")
    bars3 = ax.bar(x + width, top5, width, label="Top-5", color="#2ca06f")

    ax.set_ylabel("Accuracy (%)", fontsize=22, labelpad=16)
    ax.set_ylim(0, 103.5)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.tick_params(axis="y", labelsize=18, width=2.4, length=10, pad=10)
    ax.tick_params(axis="x", width=2.4, length=10)
    ax.set_xticks(x)
    ax.set_xticklabels(variants, rotation=15, ha="right", fontsize=20)
    ax.grid(axis="y", color="#d9dde2", linewidth=1.8)
    ax.set_axisbelow(True)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_linewidth(2.2)
    ax.spines["bottom"].set_linewidth(2.2)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.14),
        ncol=3,
        frameon=False,
        fontsize=21,
        handlelength=2.0,
        columnspacing=2.0,
    )

    def add_labels(bars, values):
        for bar, value in zip(bars, values):
            text_color = "black" if value < 70 else "white"
            y = value - 1.0 if value < 70 else value - 2.0
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                y,
                f"{value:.1f}",
                ha="center",
                va="top",
                rotation=90,
                fontsize=16,
                fontweight="bold",
                color=text_color,
            )

    add_labels(bars1, top1)
    add_labels(bars2, top3)
    add_labels(bars3, top5)

    png_path = figure_dir / "results_ablation_topk_synthetic.png"
    pdf_path = figure_dir / "results_ablation_topk_synthetic.pdf"
    fig.tight_layout(rect=[0.02, 0.02, 1, 0.94])
    fig.savefig(png_path, bbox_inches="tight", dpi=300)
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)

    readme = output_dir / "README.txt"
    readme.write_text(
        "Generated from the latest executed csi-image.ipynb evaluation results.\n"
        f"Created: {datetime.now().isoformat(timespec='seconds')}\n"
        "Figure source logic: notebook cell 26 (Top-k ablation).\n"
        f"Metrics: {metrics_path.name}\n",
        encoding="utf-8",
    )
    print(f"Saved: {png_path}")
    print(f"Saved: {pdf_path}")
    print(f"Saved: {metrics_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args()
    output_dir = args.output_dir
    if output_dir is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = Path("runs") / f"csi-image_new_run_{stamp}"
    make_figure(output_dir)


if __name__ == "__main__":
    main()
