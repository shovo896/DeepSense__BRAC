"""Local protocol checks; no GPU, downloaded images or training required."""
import ast
import contextlib
import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from csi_block_split import make_block_split, select_split, audit_image_content

ROOT = Path(__file__).resolve().parents[1]


class SplitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.images = pd.read_csv(ROOT / "scenario23_img_beam.csv")
        cls.positions = pd.read_csv(ROOT / "scenario23_pos_beam.csv")
        cls.manifest, cls.report = make_block_split(cls.images, cls.positions)
        cls.notebook = json.loads((ROOT / "csi-image.ipynb").read_text(encoding="utf-8"))

    def cell_source(self, marker):
        matches = ["".join(cell["source"]) for cell in self.notebook["cells"]
                   if cell["cell_type"] == "code" and marker in "".join(cell["source"])]
        self.assertEqual(len(matches), 1, f"Expected one code cell matching {marker}")
        return matches[0]

    def test_exact_whole_blocks_and_label_independence(self):
        self.assertEqual((self.report["train_count"], self.report["test_count"]), (9109, 2278))
        self.assertEqual(min(self.report["boundary_gaps_seconds"]), 9)
        self.assertEqual(self.manifest.groupby("block_id")["split"].nunique().max(), 1)
        images = self.images.sample(frac=1, random_state=7).copy()
        positions = self.positions.sample(frac=1, random_state=8).copy()
        images["unit1_beam"] = positions["unit1_beam"] = 1
        other, _ = make_block_split(images, positions)
        pd.testing.assert_frame_equal(self.manifest, other)
        exported = pd.read_csv(ROOT / "splits" / self.report["protocol"] / "split_manifest.csv")
        pd.testing.assert_frame_equal(self.manifest, exported, check_dtype=False)
        for bad in [self.images.iloc[:-1], pd.concat([self.images.iloc[:-1], self.images.iloc[[0]]])]:
            with self.assertRaises(ValueError):
                make_block_split(bad, self.positions)

    def test_notebook_preprocessing_and_checkpoint_guard(self):
        images = self.images.copy()
        images["fixed_img_path"] = images["unit1_rgb"]
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(np=np, pd=pd, os=os, ast=ast, hashlib=hashlib, json=json, Path=Path,
                       CFG=SimpleNamespace(NUM_CLASSES=32, POWER_LABEL_CSV_CANDIDATES=[]),
                       display=lambda *a: None, RUN_DIR=Path(tmp), split_report=self.report,
                       image_content_id="metadata-smoke-test", SPLIT_PROTOCOL=self.report["protocol"])
            for split in ("train", "test"):
                env[split + "_img_df"] = select_split(images, self.manifest, split)
                env[split + "_pos_df"] = select_split(self.positions, self.manifest, split).drop(columns="block_id")
            with contextlib.redirect_stdout(io.StringIO()):
                for marker in ("def build_merged_df(", "def normalize_df(", "def recover_raw_csi("):
                    exec(self.cell_source(marker), env)
            train, test = env["train_df"], env["test_df"]
            self.assertEqual((len(train), len(test)), (9109, 2278))
            for frame in (train, test):
                self.assertTrue(np.isfinite(frame[env["geometry_cols"] + env["radio_cols"]].values).all())
            np.testing.assert_allclose(train[env["geometry_cols"]].mean(), 0, atol=1e-12)
            np.testing.assert_allclose(train[env["geometry_cols"]].std(), 1, atol=1e-12)
            for frame in (env["raw_train_df"], env["raw_test_df"]):
                self.assertTrue((frame.groupby("block_id").head(1)[["dx", "dy"]].values == 0).all())
            before = env["feature_mean"].copy()
            env["train_df"] = env["raw_train_df"].copy()
            env["test_df"] = env["raw_test_df"].copy()
            env["test_df"].loc[:, env["feature_cols"]] += 1000
            with contextlib.redirect_stdout(io.StringIO()):
                exec(self.cell_source("def normalize_df("), env)
            pd.testing.assert_series_equal(before, env["feature_mean"])
            valid = {**env["checkpoint_provenance"], "selection_metric": "fixed_final_epoch"}
            self.assertIs(env["validate_split_checkpoint"](valid), valid)
            for bad in ({}, dict(valid, split_id="old"), dict(valid, preprocessing_id="old"),
                        dict(valid, selection_metric="best_test_top1")):
                with self.assertRaises(ValueError):
                    env["validate_split_checkpoint"](bad)

    def test_duplicate_image_content(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            paths = [str(Path(tmp) / f"{i}.png") for i in range(2)]
            for path, color in zip(paths, ("red", "blue")):
                Image.new("RGB", (8, 8), color).save(path)
            images = pd.DataFrame({"index": [1, 2], "fixed_img_path": paths})
            manifest = pd.DataFrame({"index": [1, 2], "split": ["train", "test"]})
            audit_image_content(images, manifest)
            Image.new("RGB", (8, 8), "red").save(paths[1])
            with self.assertRaises(ValueError):
                audit_image_content(images, manifest)

    def test_notebook_syntax_and_checkpoint_wiring(self):
        source = []
        for cell in self.notebook["cells"]:
            if cell["cell_type"] != "code":
                continue
            text = "".join(cell["source"])
            ast.parse("\n".join("pass" if line.lstrip().startswith(("%", "!")) else line for line in text.splitlines()))
            self.assertEqual(cell.get("outputs"), [])
            source.append(text)
        joined = "\n".join(source)
        self.assertEqual(joined.count("torch.load("), 1)
        self.assertEqual(joined.count("**checkpoint_provenance"), 4)
        self.assertNotIn('pd.concat([frames["train"], frames["val"]]', joined)
        helper = (ROOT / "tools" / "csi_block_split.py").read_text(encoding="utf-8").split('\nif __name__ == "__main__":')[0]
        self.assertTrue(self.cell_source("def make_block_split(").startswith(helper))


if __name__ == "__main__":
    unittest.main()
