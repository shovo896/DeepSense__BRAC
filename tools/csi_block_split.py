"""Label-independent temporal-block split shared with csi-image.ipynb.

Blocks end at acquisition gaps of at least five seconds. This is a temporal
holdout within Scenario 23, not a claim of independent flights or locations.
"""
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

SPLIT_PROTOCOL = "scenario23_blocks5s_9109_2278_v1"


def make_block_split(images, positions, train_count=9109, test_count=2278):
    images, positions = images.copy(), positions.copy()
    for frame in (images, positions):
        frame["index"] = pd.to_numeric(frame["index"], errors="raise").astype(int)
        if frame["index"].duplicated().any():
            raise ValueError("Duplicate sample indices in source CSVs")
    if set(images["index"]) != set(positions["index"]):
        raise ValueError("Image and position sample IDs do not match")
    if len(images) != train_count + test_count:
        raise ValueError(f"Expected {train_count + test_count} samples; got {len(images)}")
    images = images.sort_values("index").reset_index(drop=True)
    positions = positions.set_index("index").loc[images["index"]].reset_index()
    names = images["unit1_rgb"].astype(str).str.replace("\\", "/", regex=False).str.rsplit("/", n=1).str[-1]
    if names.duplicated().any():
        raise ValueError("Duplicate image filenames in source CSVs")
    parts = names.str.extract(r"^image_BS1_(\d+)_(\d{2})_(\d{2})_(\d{2})\.(?:jpg|jpeg|png)$")
    if parts.isna().any().any():
        raise ValueError("Cannot infer acquisition order/time from image filenames")
    parts = parts.astype(int)
    seconds = parts[1] * 3600 + parts[2] * 60 + parts[3]
    if (parts[0].diff().dropna() <= 0).any() or (seconds.diff().dropna() < 0).any():
        raise ValueError("Sample order is not monotonic in frame number/time")
    if "unit1_beam" in positions and not np.array_equal(images["unit1_beam"], positions["unit1_beam"]):
        raise ValueError("Image/position beam labels disagree for aligned samples")
    block_ids = (seconds.diff().fillna(0) >= 5).cumsum().astype(int)
    # Deterministic subset sum on block sizes only; no labels or scores involved.
    reachable = {0: ()}
    for block, size in block_ids.value_counts(sort=False).sort_index().items():
        for count, chosen in list(reachable.items()):
            total = count + int(size)
            if total <= test_count and total not in reachable:
                reachable[total] = chosen + (int(block),)
    if test_count not in reachable:
        raise ValueError("Exact count cannot be met without breaking temporal blocks")
    held_out = reachable[test_count]
    manifest = pd.DataFrame({
        "index": images["index"], "image_name": names,
        "time_seconds": seconds, "block_id": block_ids,
        "split": np.where(block_ids.isin(held_out), "test", "train"),
    })
    # Include labels and position data in the identity so old checkpoints cannot
    # silently be reused with changed data. They do not influence assignments.
    identity = manifest.copy()
    identity["position"] = positions["unit2_pos"].astype(str)
    identity["beam"] = images["unit1_beam"].astype(int)
    split_id = hashlib.sha256(identity.to_csv(index=False, lineterminator="\n").encode()).hexdigest()
    transitions = manifest["split"].ne(manifest["split"].shift())
    boundary_gaps = seconds.diff()[transitions & seconds.diff().notna()].astype(int).tolist()
    report = {
        "protocol": SPLIT_PROTOCOL, "split_id": split_id,
        "train_count": int((manifest["split"] == "train").sum()),
        "test_count": int((manifest["split"] == "test").sum()),
        "test_blocks": list(held_out), "block_gap_seconds": 5,
        "boundary_gaps_seconds": boundary_gaps,
        "duplicate_filenames": 0, "sample_id_overlap": 0,
        "image_content_audit": "pending: requires extracted images",
        "scope": "Temporal blocks within Scenario 23; not independent-flight or location holdout.",
    }
    assert report["train_count"] == train_count and report["test_count"] == test_count
    return manifest, report


def select_split(frame, manifest, split):
    ids = manifest.loc[manifest["split"] == split, ["index", "block_id"]]
    return ids.merge(frame, on="index", how="left", validate="one_to_one").sort_values("index").reset_index(drop=True)


def audit_image_content(images, manifest):
    """Reject identical decoded RGB images crossing train/test, even if renamed."""
    from PIL import Image
    aligned = manifest.merge(images[["index", "fixed_img_path"]], on="index", validate="one_to_one")
    seen = {}
    digests = []
    for row in aligned.itertuples(index=False):
        with Image.open(row.fixed_img_path) as image:
            rgb = image.convert("RGB")
            digest = hashlib.sha256(str(rgb.size).encode() + rgb.tobytes()).hexdigest()
        previous = seen.get(digest)
        if previous is not None and previous[0] != row.split:
            raise ValueError(f"Identical RGB image crosses splits: indices {previous[1]} and {row.index}")
        seen[digest] = (row.split, row.index)
        digests.append(digest)
    return hashlib.sha256("\n".join(digests).encode()).hexdigest()


def write_split_files(images, positions, manifest, report, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(output_dir / "split_manifest.csv", index=False)
    (output_dir / "split_audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for split in ("train", "test"):
        select_split(images, manifest, split).to_csv(output_dir / f"scenario23_img_beam_{split}.csv", index=False)
        select_split(positions, manifest, split).drop(columns="block_id").to_csv(output_dir / f"scenario23_pos_beam_{split}.csv", index=False)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    images = pd.read_csv(args.root / "scenario23_img_beam.csv")
    positions = pd.read_csv(args.root / "scenario23_pos_beam.csv")
    manifest, report = make_block_split(images, positions)
    write_split_files(images, positions, manifest, report, args.root / "splits" / SPLIT_PROTOCOL)
    print(json.dumps(report, indent=2))
