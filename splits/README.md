# CSI image: custom 9,109 / 2,278 split

`scenario23_blocks5s_9109_2278_v1/` contains the image and position CSVs,
sample manifest, and metadata audit generated from the two complete source CSVs.
Regenerate with `python tools/csi_block_split.py`. Run protocol checks with
`python tools/test_csi_block_split.py`.

The notebook pools the complete data (or the three original source partitions),
sorts by sample index, checks acquisition order against filenames, and forms
blocks at timestamp gaps of at least five seconds. A deterministic subset-sum
over block sizes assigns exactly 2,278 samples to test; the other 9,109 train.
Labels and model scores do not influence this assignment. The test blocks are
4, 6 and 7; opposite-split boundaries have gaps of 12, 11, 179 and 9 seconds.
All samples in a block belong to the same partition. Motion differences reset
at every block boundary.

Open `csi-image.ipynb` in a fresh Colab runtime and run from the top with the
dataset zip and source CSVs available at the configured paths. The notebook
also checks decoded RGB image hashes and stops if identical images cross the
split. Local image-content verification and model training have not been run
because the complete extracted image dataset is not available here.

Normalization is fitted on train only. There is no separate validation set;
the existing epoch budgets are fixed and the final checkpoint is evaluated on
test. All four model stages must be trained for this split. Checkpoints and
results live under a new protocol/split-specific Drive directory, and loads
reject mismatched split, image-content or preprocessing identities. DBA, timing
and CI cells reuse the main preprocessing in the same runtime; they no longer
rebuild the former train-plus-validation split. Figure values come from fresh
evaluation rather than the previous hardcoded scores.

This is a within-scenario temporal-block holdout, not an independent-flight,
location or future-only holdout. Time gaps and exact-duplicate checks do not
prove that similar scenes cannot recur. Do not use test scores to tune models;
doing so would require a new untouched evaluation set. Results from this split
are not directly comparable with the original official-split results. Existing
per-frame confidence intervals also do not account for within-block correlation.
