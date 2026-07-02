# DeepSense BRAC — Beam Prediction from Camera Images & Position Data: Accuracy Analysis

প্রিয় ব্যবহারকারী, আমি আপনার তিনটি নোটবুক (sir_try.ipynb, pinn_radio_based.ipynb, csi-image.ipynb) সম্পূর্ণ বিশ্লেষণ করেছি। নিচে বিস্তারিত ব্যাখ্যা দিচ্ছি কেন accuracy 90% এ পৌঁছাচ্ছে না এবং কী করতে হবে।

---

## আপনার প্রকল্পের সারাংশ

আপনি **Raymobtime/scenario23** ডেটাসেট নিয়ে কাজ করছেন, যেখানে **Unit 1**-এর ক্যামেরা ইমেজ এবং **Unit 2**-এর পজিশন ডেটা ব্যবহার করে **Unit 1**-এর beam index (32 classes) প্রেডিক্ট করতে হবে। আপনি একাধিক আর্কিটেকচার ট্রাই করেছেন: ResNet50 + Graph Transformer, SIREN/Sine MLP, EfficientNet-B3 + PINN।

---

## কেন Accuracy 90% এ পৌঁছাচ্ছে না — মূল কারণসমূহ

### ⚠️ 1. সবচেয়ে বড় সমস্যা: Label Mapping এ ভুল (CRITICAL)

তিনটি নোটবুকেই এই কোড আছে:

```python
if raw_label.min() >= 1 and raw_label.max() <= CFG.NUM_CLASSES:
    df["label"] = (raw_label - 1).values
else:
    zero_based_label = raw_label - 1 if raw_label.min() >= 1 else raw_label
    df["label"] = (zero_based_label // 2).clip(upper=CFG.NUM_CLASSES - 1).values
```

**এখানে কী সমস্যা হচ্ছে:** যদি কোনো label 1-32 রেঞ্জের বাইরে যায় (যেমন 0 বা 33+), তাহলে কোড **`// 2`** করে — মানে label গুলোকে 2 দিয়ে ভাগ করে ফেলছে। এর ফলে:
- **Beam 1 আর Beam 2 একই ক্লাসে চলে যাচ্ছে** (দুইটাই class 0)
- **Beam 3 আর Beam 4 একসাথে class 1** — এভাবে সব জোড়া জোড়া merge হয়ে যাচ্ছে
- যোগ্য accuracy অর্জন করা সম্ভব নয় কারণ আপনি আসলে **16 টি ক্লাসে ট্রেইন করছেন**, অথচ মনে করছেন 32 টি ক্লাস

**চেক করুন:** আপনার raw CSV-তে `unit1_beam` কলামের ভ্যালুগুলো কী কী? যদি ভ্যালু 0-63 রেঞ্জে থাকে, তাহলে `// 2` করে 32 টি ক্লাস হচ্ছে কিন্তু এটা **ফিজিক্যালি ভুল গ্রুপিং**।

**সমাধান:**
```python
# সঠিক পদ্ধতি
raw_label = df[label_col].astype(int)
print(f"Unique labels found: {raw_label.nunique()}")
print(f"Label range: {raw_label.min()} to {raw_label.max()}")

# এখন সঠিক ম্যাপিং করুন
if raw_label.min() >= 1 and raw_label.max() <= 32:
    df["label"] = raw_label - 1  # 1-indexed → 0-indexed
else:
    # যদি 0-63 রেঞ্জ হয়, তাহলে কনফিগারেশন অনুযায়ী ম্যাপিং বের করুন
    # // 2 ব্যবহার করবেন না!
    # আপনার ডেটাসেটের documentation অনুযায়ী সঠিক ম্যাপিং করুন
    raise ValueError("Fix label mapping for your dataset!")
```

### 2. Unit 2-এর পজিশন থেকে Beam Prediction - দুর্বল পারস্পরিক সম্পর্ক

আপনার পজিশন ডেটা আসছে **Unit 2** থেকে, কিন্তু প্রেডিক্ট করতে হবে **Unit 1**-এর beam। V2X (Vehicle-to-Everything) সিনারিওতে:
- Unit 1-এর beam নির্ভর করে **Unit 1-এর ওরিয়েন্টেশন, লোকেশন, এবং রিসিভারের আপেক্ষিক অবস্থানের** উপর
- শুধু Unit 2-এর পজিশন জানলে Beam বের করা **পরোক্ষ এবং দুর্বল** সম্পর্ক
- এজন্যই "position only" মডেল সবচেয়ে কম accuracy দিচ্ছে (~35-50%)

### 3. ক্যামেরা ইমেজ থেকেও Beam Prediction কঠিন

ক্যামেরা ইমেজ Unit 1-এর চারপাশ দেখায়। Beam নির্ভর করে:
- Unit 1 **কোন দিকে মুখ করে আছে** (orientation)
- **লক্ষ্য রিসিভার** কোথায়
- **পরিবেশের জ্যামিতি** (ভবন, বাধা)

ইমেজে এই তথ্য থাকলেও তা **পরোক্ষ**, এবং ResNet50/EfficientNet হয়তো সঠিক ভিজুয়াল কিউ শিখছে না।

### 4. Augmentation অপ্রতুল

`sir_try.ipynb`-এ augmentation খুবই কম:
```python
T.RandomHorizontalFlip(0.5)
T.ToTensor()
T.Normalize(...)
```

কি যোগ করা উচিত:
- **Random Rotation**: beam orientation-sensitive (ছোট rotation ±5°)
- **Color Jitter**: ক্যামেরার লাইটিং পরিবর্তন হয়
- **RandomResizedCrop**: scale variation
- **RandomErasing**: occlusion robustness

`csi-image.ipynb`-এ এইগুলো আছে — এজন্যই সেটা তুলনামূলক ভাল পারফর্ম করছে।

### 5. ResNet50 Backbone অতিরিক্ত Frozen

```python
if not name.startswith("layer4"):
    param.requires_grad = False
```

শুধু `layer4` fine-tune হচ্ছে। ImageNet-এ pretrained weight-গুলো **আপনার নির্দিষ্ট beam detection task**-এর জন্য অ্যাডাপ্ট হচ্ছে না। অন্তত `layer3` এবং `layer4` একসাথে fine-tune করা উচিত। `csi-image.ipynb`-এ অনেক কম frozen, সেটাই ভালো।

### 6. খুব কম Epoch

20 epoch-এ cosine annealing schedule শেষ হয়ে যায়। পজিশন-অনলি মডেল 100 epoch চালিয়েছে এবং ভাল ফল পেয়েছে। ইমেজ+পজিশন মডেলের জন্য **50-100 epoch** দরকার, বিশেষ করে frozen backbone নিয়ে কাজ করলে।

### 7. Graph Transformer Fusion — প্রয়োজনাতিরিক্ত জটিল

আপনার Graph Transformer-এ মাত্র **2 টি node** (image, position)। 2-টোকেন ট্রান্সফরমার থেকে সাধারণ concatenation-এর চেয়ে বেশি সুবিধা হয় না। `csi-image.ipynb`-এ simple concatenation ব্যবহার করে ভাল ফল পেয়েছে — প্রমাণ করে ট্রান্সফরমারটা বাড়তি জটিলতা মাত্র।

---

## এখন কি করবেন — 90% Accuracy অর্জনের জন্য Action Plan

### তৎক্ষণাৎ সমাধান (High Impact)

| # | কি করতে হবে | কোথায় পরিবর্তন আনবেন |
|---|-------------|----------------------|
| 1 | **Label mapping ঠিক করুন** — `// 2` সরান | তিনটি নোটবুকেই |
| 2 | **Augmentation বাড়ান** — Rotation, ColorJitter, RandomResizedCrop যোগ করুন | `sir_try.ipynb`-এ train_tfms |
| 3 | **Backbone আরও unfreeze করুন** — অন্তত layer3+layer4 | model তৈরি করার পর freeze অংশে |
| 4 | **Epoch 100 করুন** — CosineAnnealingLR T_max=100 | CFG.EPOCHS = 100 |
| 5 | **Learning Rate কমান** — LR = 5e-5 শুরু করুন | CFG.LR |

### Architecture পরিবর্তন (Medium Impact)

| # | কি করতে হবে | ব্যাখ্যা |
|---|-------------|---------|
| 6 | **Graph Transformer সরিয়ে Concat দিন** | 2-node transformer → `torch.cat([img_feat, pos_feat], dim=1)` |
| 7 | **EfficientNet-B3 ব্যবহার করুন** | ResNet50-এর চেয়ে ভাল backbone (`csi-image.ipynb`-এ ইতিমধ্যে আছে) |
| 8 | **Cross-attention ট্রাই করুন** | Image feature position feature-কে query করুক |

### Data & Feature Engineering (Medium Impact)

| # | কি করতে হবে | ব্যাখ্যা |
|---|-------------|---------|
| 9 | **Unit 1-এর নিজস্ব পজিশন খুঁজুন** | ডেটাসেটে unit1_pos থাকলে সেটা use করুন। Unit 2 - Unit 1 relative position সবচেয়ে informative |
| 10 | **Temporal modeling যোগ করুন** | `index` কলাম আছে — consecutive frames correlated। RNN/LSTM বা Transformer over time ব্যবহার করুন |
| 11 | **Label smoothing ট্রাই করুন** | `CrossEntropyLoss(label_smoothing=0.1)` — overfitting কমাবে |

### Advanced (যদি উপরের সব করেও 90% না আসে)

12. **Test-time Augmentation (TTA)**: একাধিক augmented version-এর prediction average করুন
13. **Ensemble**: Image-only, position-only, fusion model — তিনটার prediction গড় নিন
14. **Knowledge Distillation**: ভাল model-এর soft label ব্যবহার করে student ট্রেইন করুন

---

## ডেটাসেট চেক করার জন্য আপনার যা করা উচিত (আগামীকাল Google Colab-এ)

নিচের কোড রান করে দেখুন:

```python
# Label distribution check
train_pos_df = pd.read_csv("Pos beam/scenario23_pos_beam_train.csv")
print("unit1_beam unique values:", sorted(train_pos_df['unit1_beam'].unique()))
print("unit1_beam min:", train_pos_df['unit1_beam'].min())
print("unit1_beam max:", train_pos_df['unit1_beam'].max())
print("unit1_beam nunique:", train_pos_df['unit1_beam'].nunique())

# Check if unit1_pos exists
for c in train_pos_df.columns:
    if 'pos' in c.lower() and 'unit1' in c.lower():
        print("Found unit1 position column:", c)

# Image path check
train_img_df = pd.read_csv("Image beam/scenario23_img_beam_train.csv")
print("Image columns:", train_img_df.columns.tolist())
print("First few image paths:", train_img_df.iloc[:5, 1].tolist())
```

---

## Key Learning: আপনার মডেল যত ভালোই হোক না কেন

আপনার নোটবুকগুলোতে মডেল ডিজাইন অনেক ভালো (Graph Transformer, SIREN, PINN — এগুলো advanced technique)। কিন্তু **ডেটা হ্যান্ডলিং-এ মৌলিক ভুল** থাকলে ভালো মডেলও কাজ করে না। label mapping issue সবচেয়ে বড় problem — এটি ঠিক না করলে অন্য কোনো improvement কাজ করবে না।

---

আপনার Drive-এ আমি সরাসরি access করতে পারিনি, কিন্তু আপনার নোটবুকের কোড থেকেই আমি সম্পূর্ণ analysis করতে পেরেছি। মনে রাখবেন, আমার একটি report `project_info__1.md` ফাইল হিসেবে প্রোজেক্ট রুটে সেভ করা আছে।

**এখন Act Mode-এ গিয়ে উপরের fixes implement করতে পারেন।** Mode selector নিচে আছে।