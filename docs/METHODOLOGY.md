# AI & Machine Learning Methodology

This document outlines the theoretical formulations, mathematical models, and architectural implementations powering the **AI Wardrobe Intelligence and Personal Shopping System**.

---

## 1. Computer Vision & Feature Representation

Each clothing image \( I \) uploaded to the system is transformed into a compact, normalized 128-dimensional multi-channel visual feature descriptor \( \mathbf{v} \in \mathbb{R}^{128} \):

### A. Color Histograms (80 dimensions)
1. **RGB Distribution (48 dims):**
   - 16 bins per channel across Red, Green, and Blue color spaces:
     \[
     h_r = \text{hist}(I_R, 16), \quad h_g = \text{hist}(I_G, 16), \quad h_b = \text{hist}(I_B, 16)
     \]
2. **HSV Distribution (32 dims):**
   - 16 Hue bins (0° to 180° in OpenCV scale) capturing chromatic tone.
   - 8 Saturation bins capturing color purity.
   - 8 Value bins capturing brightness.

### B. Spatial Pooling (32 dimensions)
- A \( 4 \times 4 \) grid spatial downsampling captures garment silhouette and vertical/horizontal layout:
  \[
  \mathbf{s}_{\text{lum}} \in \mathbb{R}^{16} \quad (\text{luminance}), \quad \mathbf{s}_{\text{hue}} \in \mathbb{R}^{16} \quad (\text{dominant hue grid})
  \]

### C. Texture & Edge Descriptors (16 dimensions)
- **Sobel Gradient Magnitude:** Captures surface pattern vs. solid fabric.
  \[
  G = \sqrt{G_x^2 + G_y^2}, \quad \text{where } G_x = \text{Sobel}_x(I), \; G_y = \text{Sobel}_y(I)
  \]
- **Laplacian Variance:** Quantifies fabric texture roughness and print complexity:
  \[
  \sigma^2_{\text{Lap}} = \text{Var}(\nabla^2 I)
  \]
- Edge magnitude histogram (12 bins) + summary statistics (mean, variance, edge density).

### D. L2 Normalization
To ensure consistent cosine distance metrics across varying camera illuminations:
\[
\mathbf{\hat{v}} = \frac{\mathbf{v}}{\max(\|\mathbf{v}\|_2, 10^{-6})}
\]

---

## 2. K-Means Color Extraction & Harmony Rules

To extract dominant and accent colors, pixels \( P \in \mathbb{R}^{N \times 3} \) are clustered using **K-Means Clustering** (\( k=3 \)):
\[
\arg\min_S \sum_{i=1}^k \sum_{\mathbf{x} \in S_i} \|\mathbf{x} - \boldsymbol{\mu}_i\|^2
\]
The cluster centroid with the highest pixel cluster count is identified as the **dominant color**, and remaining clusters define **secondary accent colors**.

### Color Harmony Theory
Fashion color compatibility combines empirical fashion styling principles:
1. **Monochromatic:** Single hue family with varying lightness values (\( \text{Score} \approx 88\% \)).
2. **Neutral Anchoring:** Combining neutral staples (black, white, gray, beige, navy) with at most one primary accent color (\( \text{Score} \approx 92\% \)).
3. **Complementary:** Accents situated opposite on the color wheel (e.g. Blue + Orange/Beige, Yellow + Navy, Red + Charcoal) (\( \text{Score} \approx 86\% \)).
4. **Stark Clash Penalty:** Three or more saturated non-neutral primary hues without neutral grounding are penalized.

---

## 3. PyTorch Outfit Self-Attention Transformer

Outfit compatibility is modeled using a PyTorch neural self-attention network: `OutfitTransformerCompatibility`.

```text
Item 1: [Visual Proj (32) + Cat (12) + Color (8) + Style (4) + Occasion (4) + Season (4)] = 64 dims
Item 2: [Visual Proj (32) + Cat (12) + Color (8) + Style (4) + Occasion (4) + Season (4)] = 64 dims
Item 3: [Visual Proj (32) + Cat (12) + Color (8) + Style (4) + Occasion (4) + Season (4)] = 64 dims
                                     ↓
                    Multi-Head Self-Attention (4 Heads)
                                     ↓
                        LayerNorm & Residual Sum
                                     ↓
                      Mean Pooling Outfit Embedding
                                     ↓
                       Scoring Head MLP + Sigmoid
                                     ↓
                     Attention Compatibility Score [0, 100]
```

### Mathematical Formulation
Given an outfit represented as an item sequence \( \mathbf{X} \in \mathbb{R}^{M \times d} \) where \( M \) is the number of items and \( d = 64 \):
\[
\mathbf{Q} = \mathbf{X}\mathbf{W}_Q, \quad \mathbf{K} = \mathbf{X}\mathbf{W}_K, \quad \mathbf{V} = \mathbf{X}\mathbf{W}_V
\]
\[
\text{Attention}(\mathbf{Q}, \mathbf{K}, \mathbf{V}) = \text{softmax}\left(\frac{\mathbf{Q}\mathbf{K}^T}{\sqrt{d_k}}\right)\mathbf{V}
\]
The attention weight matrix \( \mathbf{A} \in \mathbb{R}^{M \times M} \) explicitly models pairwise affinity (e.g., how the Top attends to the Bottom and Footwear), providing **Explainable AI** transparency.

### Composite Score Formula
\[
\text{Score}_{\text{composite}} = 0.40 \cdot S_{\text{attention}} + 0.30 \cdot S_{\text{color}} + 0.20 \cdot S_{\text{structure}} + 0.10 \cdot S_{\text{occasion}}
\]

---

## 4. Vector Similarity & Duplicate Retrieval

Given user item embeddings \( \{\mathbf{e}_1, \mathbf{e}_2, \dots, \mathbf{e}_N\} \) and candidate vector \( \mathbf{q} \), similarity is evaluated using **Cosine Similarity**:
\[
\text{Sim}(\mathbf{q}, \mathbf{e}_i) = \frac{\mathbf{q} \cdot \mathbf{e}_i}{\|\mathbf{q}\|_2 \|\mathbf{e}_i\|_2}
\]
- When \( \text{Sim} \ge 0.88 \), the pair is flagged as a **near-identical duplicate**.
- Vector lookups are powered by **FAISS** (`IndexFlatIP`) with sub-millisecond query time.

---

## 5. Multi-Criteria Decision Analysis (MCDA) for "Should I Buy?"

To combat fast-fashion waste and impulse purchases, candidate items are evaluated across four criteria:

1. **Cost-Per-Wear Efficiency (\( S_{\text{cpw}} \)):**
   \[
   \text{CPW} = \frac{\text{Price}}{\text{Expected Wears}}
   \]
   Lower CPW yields higher score index (\( \le ₹60 \to 95 \), \( \le ₹150 \to 80 \), \( > ₹300 \to 30 \)).
2. **Wardrobe Gap Coverage (\( S_{\text{gap}} \)):**
   Checks whether the category fills a detected gap in the user's wardrobe (e.g., missing formal bottom, zero footwear).
3. **Outfit Expansion Count (\( S_{\text{outfit}} \)):**
   Calculates how many new combinatorial outfits are unlocked with existing wardrobe pieces:
   \[
   S_{\text{outfit}} = \min(100, N_{\text{new}} \times 15)
   \]
4. **Similarity / Clutter Penalty (\( P_{\text{sim}} \)):**
   Penalizes items that closely duplicate existing wardrobe clothes:
   \[
   P_{\text{sim}} = 40.0 \quad (\text{if } \text{Sim} \ge 0.88)
   \]

### Decision Composite Index
\[
\text{Index}_{\text{buy}} = 0.30 \cdot S_{\text{gap}} + 0.25 \cdot S_{\text{outfit}} + 0.25 \cdot S_{\text{cpw}} - 0.20 \cdot P_{\text{sim}}
\]

- \( \text{Index} \ge 66 \implies \) **BUY**
- \( 46 \le \text{Index} < 66 \implies \) **MAYBE**
- \( \text{Index} < 46 \implies \) **SKIP**

---

## 6. Dataset Training & Experimental Results (Polyvore Outfits)

In accordance with the **OutfitTransformer** (Sarkar et al., WACV 2023) methodology:

- **Dataset:** Public Polyvore Outfits subset (`Marqo/polyvore` on Hugging Face) filtered to **1,403** apparel items across **311** complete outfits with strictly disjoint outfit splits:
  - Train: **217 outfits** (`985` items)
  - Validation: **46 outfits** (`210` items)
  - Test: **48 outfits** (`208` items)
- **Stage 1 — ResNet-18 Category Classifier (`models/category_classifier_resnet18.pt`):**
  - Pretrained ImageNet ResNet-18 backbone (`512-dim`) + trainable MLP head over `13` canonical apparel categories.
  - Held-out Test Accuracy: **87.98% Top-1**, **94.71% Top-3**.
- **Stage 2 — Compatibility Prediction Pre-training (`models/outfit_transformer_cp.pt`):**
  - Trained using the learnable `x_outfit` token and `SigmoidFocalLoss` (\(\gamma = 2.0\)) on positive vs. dynamically sampled negative outfits.
  - Held-out Test metrics on the 48-outfit split: **CP AUC-ROC = 0.5273**, **FITB Accuracy = 22.92%** (consistent with Transformers requiring larger outfit volumes for pairwise/global generalization; rule-based color & structure heuristics complement small-data inference).
- **Stage 3 — Complementary Item Retrieval (`models/outfit_transformer_cir.pt`):**
  - Initialized from Stage 2 CP weights and fine-tuned using the **Target Item Token** (`s = [x_img_empty || E_text(T)]`), **Set-Wise Outfit Ranking Loss** (\(L_{\text{All}} + L_{\text{Hard}}\)), and **curriculum negative sampling** indexed with **FAISS `IndexFlatIP`**.
  - Category-only query evaluation (48 test queries): **R@1 = 4.17%**, **R@5 = 22.92%**, **R@10 = 35.42%**, **R@30 = 83.33%**, **FITB = 29.79%**.
  - Multimodal (Image + Text description) query evaluation: **R@1 = 45.83%**, **R@5 = 70.83%**, **R@10 = 83.33%**, **FITB = 91.49%**.
- **Reproducibility:** Run `python -m ml.training.download_polyvore` followed by `python -m ml.training.train_outfit_transformer` to regenerate checkpoints and `models/training_metrics.json`.

