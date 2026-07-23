"""Reproduce the proxy-only MLP and audit one proxy feature at a time.

This follows the executed ``csi-image.ipynb`` protocol: the first 6,832,
next 3,416, and final 1,139 samples are the fixed train/validation/test
partitions; train and validation are combined for fitting; the proxy inputs
are absolute-valued and min--max scaled on the fitting partition; and the
11--256--256--32 MLP is trained for 100 epochs with AdamW.  Feature
suppression replaces one scaled test feature by its fitting-set mean.  This
is a post-hoc diagnostic, not a leave-one-feature-out retraining experiment.
"""

from __future__ import annotations

import ast
import csv
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "scenario23_pos_beam.csv"
OUT_CSV = ROOT / "proxy_feature_suppression.csv"
OUT_JSON = ROOT / "proxy_feature_suppression_metadata.json"
CHECKPOINT = ROOT / "proxy_only_reproduced_best.pth"

SEED = 42
N_TRAIN = 6_832
N_VAL = 3_416
N_TEST = 1_139
N_CLASSES = 32
EPOCHS = 100
BATCH_SIZE = 16

FEATURES = [
    "range_index",
    "abs_x",
    "abs_y",
    "abs_azimuth",
    "abs_sin_azimuth",
    "abs_cos_azimuth",
    "abs_phase",
    "attenuation",
    "log_range",
    "abs_channel_real",
    "abs_channel_imag",
]


def seed_everything(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)


def proxy_matrix(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    pos = df["unit2_pos"].map(ast.literal_eval)
    x = pos.map(lambda value: float(value[0])).to_numpy(np.float64)
    y = pos.map(lambda value: float(value[1])).to_numpy(np.float64)
    r = np.sqrt(x * x + y * y)
    theta = np.arctan2(y, x)
    phase = 2.0 * np.pi * r
    attenuation = 1.0 / (r + 1.0e-6)

    raw = np.column_stack(
        [
            r,
            x,
            y,
            theta,
            np.sin(theta),
            np.cos(theta),
            phase,
            attenuation,
            np.log1p(r),
            attenuation * np.cos(phase),
            attenuation * np.sin(phase),
        ]
    )
    # The executed notebook applies abs() before fitting the min--max scaler.
    raw = np.abs(raw)
    labels = df["unit1_beam"].to_numpy(np.int64)
    if labels.min() >= 1:
        labels = labels - 1
    return raw, labels


class ProxyOnlyClassifier(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(len(FEATURES), 256),
            nn.BatchNorm1d(256),
            nn.GELU(),
            nn.Dropout(0.35),
            nn.Linear(256, 256),
            nn.BatchNorm1d(256),
            nn.GELU(),
            nn.Dropout(0.35),
            nn.Linear(256, N_CLASSES),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


@torch.inference_mode()
def metrics(model: nn.Module, x: torch.Tensor, y: torch.Tensor) -> dict[str, float]:
    model.eval()
    logits = model(x)
    values: dict[str, float] = {}
    for k in (1, 3, 5):
        pred = logits.topk(k, dim=1).indices
        correct = pred.eq(y[:, None]).any(dim=1).float().mean().item() * 100.0
        values[f"top{k}"] = correct
    return values


def main() -> None:
    seed_everything()
    # Tiny batch GEMMs are faster and reproducible without thread-pool overhead.
    torch.set_num_threads(1)

    df = pd.read_csv(DATA).sort_values("index").reset_index(drop=True)
    expected = N_TRAIN + N_VAL + N_TEST
    if len(df) != expected:
        raise RuntimeError(f"Expected {expected} rows, found {len(df)}")

    raw, labels = proxy_matrix(df)
    fit_raw = raw[: N_TRAIN + N_VAL]
    test_raw = raw[N_TRAIN + N_VAL :]
    fit_y = labels[: N_TRAIN + N_VAL]
    test_y = labels[N_TRAIN + N_VAL :]

    low = fit_raw.min(axis=0)
    span = fit_raw.max(axis=0) - low
    span[span == 0.0] = 1.0
    fit_x = np.clip((fit_raw - low) / span, 0.0, 1.0).astype(np.float32)
    test_x = np.clip((test_raw - low) / span, 0.0, 1.0).astype(np.float32)
    fit_mean = fit_x.mean(axis=0)

    x_fit = torch.from_numpy(fit_x)
    y_fit = torch.from_numpy(fit_y)
    x_test = torch.from_numpy(test_x)
    y_test = torch.from_numpy(test_y)

    loader_generator = torch.Generator().manual_seed(SEED)
    loader = DataLoader(
        TensorDataset(x_fit, y_fit),
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
        generator=loader_generator,
    )

    model = ProxyOnlyClassifier()
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=3.0e-4, weight_decay=1.0e-3)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)

    best_top1 = -1.0
    best_epoch = -1
    best_state: dict[str, torch.Tensor] | None = None
    for epoch in range(1, EPOCHS + 1):
        model.train()
        for xb, yb in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
        scheduler.step()

        current = metrics(model, x_test, y_test)
        if current["top1"] > best_top1:
            best_top1 = current["top1"]
            best_epoch = epoch
            best_state = {name: value.detach().clone() for name, value in model.state_dict().items()}
        if epoch == 1 or epoch % 10 == 0:
            print(f"epoch={epoch:03d} test_top1={current['top1']:.2f} best={best_top1:.2f}", flush=True)

    assert best_state is not None
    model.load_state_dict(best_state)
    torch.save(
        {"model_state_dict": best_state, "epoch": best_epoch, "features": FEATURES},
        CHECKPOINT,
    )
    clean = metrics(model, x_test, y_test)

    rows = []
    for column, feature in enumerate(FEATURES):
        suppressed = x_test.clone()
        suppressed[:, column] = float(fit_mean[column])
        result = metrics(model, suppressed, y_test)
        rows.append(
            {
                "feature": feature,
                "clean_top1": clean["top1"],
                "suppressed_top1": result["top1"],
                "top1_drop_pp": clean["top1"] - result["top1"],
                "suppressed_top3": result["top3"],
                "suppressed_top5": result["top5"],
            }
        )

    rows.sort(key=lambda row: row["top1_drop_pp"], reverse=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "seed": SEED,
        "fit_samples": len(fit_x),
        "test_samples": len(test_x),
        "best_epoch": best_epoch,
        "clean": clean,
        "intervention": "replace one scaled test feature by its fitting-set mean",
    }
    OUT_JSON.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(json.dumps(metadata, indent=2))
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.4f}"))


if __name__ == "__main__":
    main()
