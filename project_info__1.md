# DeepSense BRAC — Beam Prediction from Camera Images & Position Data: Accuracy Analysis

## Summary

This project aims to predict the **beam index (32 classes)** of **Unit 1** using **camera images from Unit 1** and **position data from Unit 2** in a vehicular/mobile scenario (scenario23). The dataset comes from a Raymobtime/synthetic environment. Multiple architectures have been tested: ResNet50 + Graph Transformer fusion, SIREN/Sine-activated MLPs, position-only engineered features, and EfficientNet-B3 + CNN-based fusion with PINN regularization. **The reported accuracy is not reaching 90%** — this report diagnoses why and recommends specific improvements.

## Architecture Overview of All Notebooks

Three notebooks exist:

| Notebook | Approach | Best Potential Accuracy |
|----------|----------|----------------------|
| `sir_try.ipynb` | ResNet50 image encoder + MLP position encoder → Graph Transformer fusion → classifier | ~50-65% Top1 |
| `pinn_radio_based.ipynb` | Position-only → engineered radio proxy features → MLP with Sine/SIREN + PINN losses | ~35-50% Top1 (position only) |
| `csi-image.ipynb` | EfficientNet-B3 image encoder + geometry features + CSI proxy features → concat fusion + PINN | ~60-75% Top1 |

## Root Causes for Low Accuracy (< 90%)

### 1. **Problematic Label Mapping (CRITICAL — Most Likely Issue)**

In all three notebooks, the label mapping logic has a **dangerous fallback**:

```python
if raw_label.min() >= 1 and raw_label.max() <= CFG.NUM_CLASSES:
    df["label"] = (raw_label - 1).values
else:
    zero_based_label = raw_label - 1 if raw_label.min() >= 1 else raw_label
    df["label"] = (zero_based_label // 2).clip(upper=CFG.NUM_CLASSES - 1).values
```

**What goes wrong**: If any label in the dataset falls outside the 1–32 range, the code enters the `else` branch and performs `// 2` (floor division by 2). This:
- **Merges adjacent beam classes**: beam 1 & 2 → class 0, beam 3 & 4 → class 1, etc.
- **Loses information**: if the true task has 32 distinct beams, merging them into 16 effective classes reduces the ceiling
- **Creates label mapping inconsistency**: The `clip(upper=31)` also silently truncates any labels >= 64

**Check**: You need to examine the actual label values in the CSV. If `unit1_beam` values range from, say, 0 to 63, then `// 2` would create ~32 classes but with incorrect grouping (beam 0 & 1 → class 0, beam 2 & 3 → class 1). This is fundamentally wrong because the physical beam pattern doesn't group by adjacent pairs.

**Fix**: 
- First **inspect** the actual label distribution in the raw CSV
- Remove the `// 2` fallback entirely
- If labels are 1-indexed, simply subtract 1
- If labels are 0-indexed, keep as-is
- If labels are in range 0–63 but there are truly 32 classes, find the correct mapping (it's probably not `// 2`)

### 2. **Weak Predictive Signal from Unit 2 Position**

The position data comes from **Unit 2**, while the beam prediction target is **Unit 1's beam**. In a vehicle-to-everything (V2X) scenario:
- Unit 1's beam depends on **Unit 1's orientation, location, and the relative position of the receiver**
- Unit 2's position alone is **indirectly related** at best
- The geometry features derived from `unit2_pos` (x, y, radius, angle, etc.) are **proxy features with limited correlation to the beam index**

This explains why the "position only" model achieves the lowest accuracy (~35-50%).

### 3. **Weak Image-to-Beam Correlation**

The camera image captures Unit 1's surroundings. The beam index depends on:
- The **direction** Unit 1 is pointing
- The **location of the target receiver** relative to Unit 1
- Potentially the **environment geometry** (buildings, obstacles visible in the camera)

While a camera image can contain some of this information, it's an **indirect measurement**. The ResNet50/EfficientNet-B3 image features might not be learning the right spatial/directional cues.

### 4. **Insufficient Augmentation for the Task**

The training transforms in `sir_try.ipynb` are minimal:
```python
T.RandomHorizontalFlip(0.5)
T.ToTensor()
T.Normalize(...)
```

Missing:
- **Random rotation**: Beam direction is orientation-sensitive. Small rotations (e.g., ±5°) should be included
- **Color jitter**: Camera lighting conditions vary
- **RandomResizedCrop**: The `csi-image.ipynb` has better augmentation (RandomResizedCrop, ColorJitter, RandomRotation, RandomErasing) which likely contributes to its better performance

### 5. **ResNet50 Backbone Frozen Too Aggressively**

```python
for name, param in model.image_encoder.net.named_parameters():
    if not name.startswith("layer4"):
        param.requires_grad = False
```

Only `layer4` is fine-tuned. The earlier layers (which detect edges, textures, shapes) remain frozen from ImageNet. For a specialized task like beam-from-camera, **more layers should be unfrozen** (at least `layer3` or even `layer2`+). The `csi-image.ipynb` freezes even less (only `conv_stem`, `bn1`, `blocks.0`) which is better.

### 6. **Low Training Epoch Count**

In `sir_try.ipynb`, only 20 epochs with CosineAnnealingLR. The position-only model uses 100 epochs. The image+position model likely needs 50-100 epochs to converge properly, especially with a frozen backbone.

### 7. **Potential Data Mismatch / Missing Images**

The CSV image path resolution is fragile:
```python
image_map.get(os.path.basename(str(x).strip()), str(x))
```

If any images are missing (not found in the zip), those rows may have invalid paths. The code prints "Missing" count but doesn't filter them out in the first version of `sir_try.ipynb`. In later versions (the second cell block), they do filter, but the initial data loading may have been contaminated.

### 8. **Position Features Not Informative Enough**

The raw position features are just `unit2_pos` which is parsed as [x, y]. The engineered features (radius, angle, sin/cos, x², y², xy) are reasonable but may not capture the **nonlinear mapping** from Unit 2's position to Unit 1's beam.

### 9. **Model Capacity vs Task Difficulty**

The Graph Transformer fusion with only 2 nodes (image, position) is essentially a **2-token transformer** — very limited. Self-attention between just 2 tokens doesn't provide much benefit over simple concatenation. The `csi-image.ipynb` uses simple concatenation and gets better results, suggesting the transformer overhead isn't helping.

## What To Do: Action Plan to Reach Higher Accuracy

### Immediate Fixes (High Impact)

1. **Fix the label mapping**: Remove `// 2`. Inspect raw labels. Map correctly (1-indexed → 0-indexed). Verify label distribution has exactly 32 classes.

```python
# Correct approach
raw_label = df[label_col].astype(int)
assert raw_label.nunique() == CFG.NUM_CLASSES, f"Found {raw_label.nunique()} unique labels, expected {CFG.NUM_CLASSES}"
if raw_label.min() >= 1:
    df["label"] = raw_label - 1
else:
    df["label"] = raw_label
```

2. **Increase training epochs**: 50-100 epochs with cosine annealing.

3. **Unfreeze more backbone layers**: At minimum `layer3`+`layer4`. For production: unfreeze from `layer2` onwards.

4. **Add stronger augmentation**:
```python
train_tfms = T.Compose([
    T.Resize((256, 256)),
    T.RandomResizedCrop(224, scale=(0.8, 1.0)),
    T.RandomRotation(10),
    T.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.1, hue=0.05),
    T.RandomHorizontalFlip(p=0.5),
    T.ToTensor(),
    T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    T.RandomErasing(p=0.1, scale=(0.02, 0.1)),
])
```

### Architecture Changes (Medium Impact)

5. **Replace Graph Transformer with cross-attention or simple fusion**: The 2-token transformer is over-engineered. Try:
   - **Simple concatenation**: `[img_feat; pos_feat]` → classifier (works better per `csi-image.ipynb`)
   - **Cross-attention**: image feature queries position feature (or vice versa)
   - **FiLM conditioning**: modulate image features with position

6. **Try a stronger image backbone**: EfficientNet-B3 (already in `csi-image.ipynb`) or ConvNeXt-Tiny should outperform ResNet50.

7. **Add explicit coordinate convolution**: Instead of feeding position as flat features, embed them into the image feature space using spatial transformers or coordinate convolutional layers.

### Data & Feature Engineering (Medium Impact)

8. **Use Unit 1's own position if available**: The dataset might have position data for both units. Using relative position (Unit 2 - Unit 1) as features is much more informative than Unit 2 alone.

9. **Use the sequential nature of the data**: The data has an `index` column. Beam predictions across consecutive frames are correlated. Add:
   - **Temporal features**: velocity, acceleration, past beam predictions
   - **RNN/Transformer over time**: process sequences of frames

10. **Better CSI proxy features**: The `csi-image.ipynb` has detailed CSI proxy features but they're all derived from Unit 2's position. Consider using actual wireless measurements if available in the dataset.

### Hyperparameter Tuning (Lower Impact)

11. **Learning rate sweep**: Try LR from 1e-5 to 5e-4 with warmup
12. **Increase batch size**: 32 is fine, but 64-128 with gradient accumulation may help
13. **Label smoothing**: Use `nn.CrossEntropyLoss(label_smoothing=0.1)` — `pinn_radio_based.ipynb` already tries this
14. **Weight decay tuning**: Try 1e-5 to 5e-4

### Advanced Ideas (If Data Limitations Are the Bottleneck)

15. **Test-time augmentation (TTA)**: Average predictions over multiple augmented versions of each test image
16. **Ensemble**: Combine predictions from image-only, position-only, and fusion models
17. **Knowledge distillation**: Train a smaller student on the best teacher model's soft labels
18. **Self-supervised pretraining**: Use SimCLR/MAE on the camera images to learn better visual representations before fine-tuning

## Key Files Reference

| File | Purpose |
|------|---------|
| `sir_try.ipynb` | Main experimentation notebook with ResNet50 + Graph Transformer |
| `pinn_radio_based.ipynb` | Position-only MLP with SIREN activation + PINN losses |
| `csi-image.ipynb` | EfficientNet-B3 + geometry + CSI proxy features + PINN + diagnostics (most advanced) |

## Recommended Reading Order

1. `sir_try.ipynb` — Understand the overall pipeline, data loading, label mapping
2. `csi-image.ipynb` — Study the more advanced augmentation, architecture, and diagnostics (SHAP/LIME/ablation)
3. ***then implement fixes***: fix label mapping first, then add better augmentation, unfreeze more layers, increase epochs
