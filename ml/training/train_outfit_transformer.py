"""
End-to-End Training & Evaluation Pipeline for OutfitTransformer (WACV 2023)
on the Polyvore Outfits Dataset (`data/polyvore`).

Executes:
1. Supervised ResNet-18 Category Classifier training on Polyvore apparel categories.
2. OutfitTransformer Compatibility Prediction (CP) pre-training with Sigmoid Focal Loss
   and dynamic negative sampling + regularization to avoid small-split memorization.
3. OutfitTransformer Complementary Item Retrieval (CIR) fine-tuning with Set-Wise Outfit
   Ranking Loss (L_All + L_Hard) and curriculum negative sampling (evaluated using both
   category-only queries per Paper Table 6 and text queries).
4. Held-out Test Set Evaluation (Top-1/Top-3 Classifier Acc, CP AUC-ROC, FITB Accuracy,
   and FAISS CIR Recall@K).
"""

import json
import random
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import faiss
import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import roc_auc_score

from ml.models.attention import (
    CAT_TO_IDX,
    COLOR_TO_IDX,
    OCC_TO_IDX,
    SEASON_TO_IDX,
    STYLE_TO_IDX,
    OutfitTransformerCompatibility,
    SetWiseOutfitRankingLoss,
    SigmoidFocalLoss,
)

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data" / "polyvore"
MODELS_DIR = ROOT_DIR / "models"


def infer_color_from_text(text: str) -> str:
    t = (text or "").lower()
    for col in [
        "black", "white", "navy", "blue", "gray", "grey", "beige", "brown",
        "cream", "red", "green", "olive", "yellow", "pink", "purple", "maroon", "orange",
    ]:
        if col in t:
            return "gray" if col == "grey" else col
    return "unknown"


def load_polyvore_artifacts():
    items_list = json.loads((DATA_DIR / "items.json").read_text(encoding="utf-8"))
    splits = json.loads((DATA_DIR / "outfits_splits.json").read_text(encoding="utf-8"))
    resnet_feats = torch.load(DATA_DIR / "resnet18_features.pt", map_location="cpu", weights_only=False)
    vis128_feats = torch.load(DATA_DIR / "visual128_features.pt", map_location="cpu", weights_only=False)

    items_by_id: Dict[str, Dict] = {}
    for it in items_list:
        iid = it["item_id"]
        it["dominant_color"] = infer_color_from_text(it.get("text", ""))
        it["style"] = "casual"
        it["occasion"] = "casual outing"
        it["season"] = "all-season"
        it["resnet_embedding"] = resnet_feats.get(iid)
        it["embedding"] = vis128_feats.get(iid)
        items_by_id[iid] = it

    return items_list, items_by_id, splits


class ResNetCategoryHead(nn.Module):
    def __init__(self, in_dim: int = 512, num_classes: int = 12):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Dropout(0.25),
            nn.Linear(256, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def train_category_classifier(
    items_by_id: Dict[str, Dict], splits: Dict[str, List[Dict]], device: torch.device
) -> Dict:
    print("\n--- Stage 1: Training ResNet-18 Category Classifier on Polyvore ---")
    train_ids = [iid for o in splits["train"] for iid in o["item_ids"] if iid in items_by_id]
    val_ids = [iid for o in splits["val"] for iid in o["item_ids"] if iid in items_by_id]
    test_ids = [iid for o in splits["test"] for iid in o["item_ids"] if iid in items_by_id]

    classes = sorted({items_by_id[iid]["category"] for iid in train_ids})
    cls_to_idx = {c: i for i, c in enumerate(classes)}

    def build_xy(ids: List[str]):
        xs, ys = [], []
        for iid in ids:
            cat = items_by_id[iid]["category"]
            feat = items_by_id[iid].get("resnet_embedding")
            if cat in cls_to_idx and feat is not None:
                xs.append(feat)
                ys.append(cls_to_idx[cat])
        return torch.tensor(np.array(xs), dtype=torch.float32), torch.tensor(ys, dtype=torch.long)

    X_train, y_train = build_xy(train_ids)
    X_val, y_val = build_xy(val_ids)
    X_test, y_test = build_xy(test_ids)

    model = ResNetCategoryHead(in_dim=512, num_classes=len(classes)).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    crit = nn.CrossEntropyLoss()

    best_val_acc = -1.0
    best_state = None
    batch_size = 64

    for epoch in range(25):
        model.train()
        perm = torch.randperm(len(X_train))
        for i in range(0, len(X_train), batch_size):
            idx = perm[i : i + batch_size]
            if len(idx) < 2:
                continue
            bx, by = X_train[idx].to(device), y_train[idx].to(device)
            opt.zero_grad()
            loss = crit(model(bx), by)
            loss.backward()
            opt.step()

        model.eval()
        with torch.no_grad():
            val_acc = float((model(X_val.to(device)).argmax(dim=1).cpu() == y_val).float().mean()) if len(X_val) > 0 else 0.0
            if val_acc >= best_val_acc:
                best_val_acc = val_acc
                best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}

    if best_state:
        model.load_state_dict(best_state)
    model.eval()

    with torch.no_grad():
        test_logits = model(X_test.to(device))
        top1 = float((test_logits.argmax(dim=1).cpu() == y_test).float().mean())
        k3 = min(3, len(classes))
        top3_preds = test_logits.topk(k3, dim=1).indices.cpu()
        top3 = float(sum(int(y_test[i].item() in top3_preds[i].tolist()) for i in range(len(y_test))) / max(1, len(y_test)))

    torch.save(
        {"state_dict": model.state_dict(), "classes": classes},
        MODELS_DIR / "category_classifier_resnet18.pt",
    )
    print(f"Classifier Results -> Val Top-1: {best_val_acc:.3f}, Test Top-1: {top1:.3f}, Test Top-3: {top3:.3f} ({len(classes)} classes)")
    return {
        "num_classes": len(classes),
        "classes": classes,
        "train_samples": len(X_train),
        "val_samples": len(X_val),
        "test_samples": len(X_test),
        "val_top1_acc": round(best_val_acc, 4),
        "test_top1_acc": round(top1, 4),
        "test_top3_acc": round(top3, 4),
    }


def encode_items_dict(
    model: OutfitTransformerCompatibility, items: List[Dict], use_text: bool = True
) -> torch.Tensor:
    texts = []
    cat_idxs, col_idxs, sty_idxs, occ_idxs, sea_idxs = [], [], [], [], []
    resnet_list, vis_list = [], []

    for it in items:
        if use_text:
            text_parts = [str(it.get("text", "")), str(it.get("raw_category", "")), str(it.get("category", ""))]
        else:
            text_parts = [str(it.get("category", ""))]
        texts.append(" ".join(p for p in text_parts if p).strip() or "clothing")
        cat_idxs.append(CAT_TO_IDX.get(str(it.get("category", "")).lower(), 0))
        col_idxs.append(COLOR_TO_IDX.get(str(it.get("dominant_color", "")).lower(), 0))
        sty_idxs.append(STYLE_TO_IDX.get(str(it.get("style", "")).lower(), 0))
        occ_idxs.append(OCC_TO_IDX.get(str(it.get("occasion", "")).lower(), 0))
        sea_idxs.append(SEASON_TO_IDX.get(str(it.get("season", "")).lower(), 0))
        if it.get("resnet_embedding") is not None:
            resnet_list.append(it["resnet_embedding"])
        else:
            vis_list.append(it.get("embedding") if it.get("embedding") is not None else np.zeros(128, dtype=np.float32))

    resnet_t = torch.tensor(np.array(resnet_list), dtype=torch.float32) if len(resnet_list) == len(items) else None
    vis_t = torch.tensor(np.array(vis_list), dtype=torch.float32) if resnet_t is None else None

    return model.encode_item_batch(
        resnet_t,
        vis_t,
        texts,
        torch.tensor(cat_idxs, dtype=torch.long),
        torch.tensor(col_idxs, dtype=torch.long),
        torch.tensor(sty_idxs, dtype=torch.long),
        torch.tensor(occ_idxs, dtype=torch.long),
        torch.tensor(sea_idxs, dtype=torch.long),
    )


def build_cp_pairs(
    outfits: List[Dict], items_by_id: Dict[str, Dict], seed: int = 42, neg_ratio: int = 1
) -> List[Tuple[List[str], int]]:
    rng = random.Random(seed)
    all_item_ids = [iid for o in outfits for iid in o["item_ids"] if iid in items_by_id]
    by_cat = defaultdict(list)
    for iid in all_item_ids:
        by_cat[items_by_id[iid]["category"]].append(iid)

    samples = []
    for o in outfits:
        pos_ids = [iid for iid in o["item_ids"] if iid in items_by_id]
        if len(pos_ids) < 2:
            continue
        samples.append((pos_ids, 1))

        for _ in range(neg_ratio):
            neg_ids = list(pos_ids)
            num_replace = len(neg_ids) if len(neg_ids) <= 3 else max(2, len(neg_ids) - 1)
            replace_positions = rng.sample(range(len(neg_ids)), k=min(num_replace, len(neg_ids)))
            for pos in replace_positions:
                orig_id = neg_ids[pos]
                orig_cat = items_by_id[orig_id]["category"]
                pool = [c for c in by_cat[orig_cat] if c != orig_id]
                if not pool:
                    pool = [c for c in all_item_ids if c != orig_id]
                neg_ids[pos] = rng.choice(pool)
            samples.append((neg_ids, 0))

    return samples


def evaluate_fitb(
    model: OutfitTransformerCompatibility,
    outfits: List[Dict],
    items_by_id: Dict[str, Dict],
    seed: int = 123,
) -> float:
    rng = random.Random(seed)
    split_items = [iid for o in outfits for iid in o["item_ids"] if iid in items_by_id]
    by_cat = defaultdict(list)
    for iid in split_items:
        by_cat[items_by_id[iid]["category"]].append(iid)

    correct = 0
    total = 0
    model.eval()
    with torch.no_grad():
        for o in outfits:
            ids = [iid for iid in o["item_ids"] if iid in items_by_id]
            if len(ids) < 3:
                continue
            blank_idx = rng.randrange(len(ids))
            gt_id = ids[blank_idx]
            gt_cat = items_by_id[gt_id]["category"]
            partial = [iid for idx, iid in enumerate(ids) if idx != blank_idx]

            pool = [c for c in by_cat[gt_cat] if c != gt_id and c not in partial]
            if len(pool) < 3:
                pool = [c for c in split_items if c != gt_id and c not in partial]
            if len(pool) < 3:
                continue
            distractors = rng.sample(pool, 3)
            choices = [gt_id] + distractors

            cand_scores = []
            for ch in choices:
                seq_items = [items_by_id[iid] for iid in (partial + [ch])]
                seq_emb = encode_items_dict(model, seq_items, use_text=False).unsqueeze(0)
                score, _ = model.forward_cp(seq_emb, return_logits=False)
                cand_scores.append(float(score.item()))

            if int(np.argmax(cand_scores)) == 0:
                correct += 1
            total += 1
    return correct / max(1, total)


def train_compatibility_prediction(
    items_by_id: Dict[str, Dict], splits: Dict[str, List[Dict]], device: torch.device
) -> Tuple[OutfitTransformerCompatibility, Dict]:
    print("\n--- Stage 2: Pre-Training OutfitTransformer on Compatibility Prediction (CP + Focal Loss) ---")
    model = OutfitTransformerCompatibility().to(device)
    criterion = SigmoidFocalLoss(alpha=0.5, gamma=2.0)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-4, weight_decay=1e-2)

    val_pairs = build_cp_pairs(splits["val"], items_by_id, seed=43, neg_ratio=1)
    test_pairs = build_cp_pairs(splits["test"], items_by_id, seed=44, neg_ratio=1)

    def eval_cp_auc(pairs: List[Tuple[List[str], int]]) -> float:
        model.eval()
        y_true, y_score = [], []
        with torch.no_grad():
            for item_ids, label in pairs:
                seq_emb = encode_items_dict(model, [items_by_id[iid] for iid in item_ids], use_text=False).unsqueeze(0)
                prob, _ = model.forward_cp(seq_emb, return_logits=False)
                y_true.append(label)
                y_score.append(float(prob.item()))
        if len(set(y_true)) < 2:
            return 0.5
        return float(roc_auc_score(y_true, y_score))

    best_val_auc = -1.0
    best_state = None
    batch_size = 24
    rng = random.Random(42)

    for epoch in range(20):
        model.train()
        # Generate fresh dynamic negatives every epoch to prevent ID memorization
        train_pairs = build_cp_pairs(splits["train"], items_by_id, seed=1000 + epoch, neg_ratio=2)
        rng.shuffle(train_pairs)
        total_loss = 0.0
        steps = 0

        for i in range(0, len(train_pairs), batch_size):
            batch = train_pairs[i : i + batch_size]
            max_len = max(len(ids) for ids, _ in batch)
            B = len(batch)

            flat_items = []
            lengths = []
            labels = []
            for ids, lbl in batch:
                lengths.append(len(ids))
                labels.append(lbl)
                for iid in ids:
                    flat_items.append(items_by_id[iid])

            # Train CP primarily on ResNet-18 visual features + categories/colors (robust generalization)
            encoded_flat = encode_items_dict(model, flat_items, use_text=False)
            padded = torch.zeros((B, max_len, model.embed_dim), dtype=torch.float32, device=device)
            pad_mask = torch.ones((B, max_len), dtype=torch.bool, device=device)

            cursor = 0
            for b_idx, length in enumerate(lengths):
                padded[b_idx, :length, :] = encoded_flat[cursor : cursor + length]
                pad_mask[b_idx, :length] = False
                cursor += length

            optimizer.zero_grad()
            logits, _ = model.forward_cp(padded, key_padding_mask=pad_mask, return_logits=True)
            loss = criterion(logits, torch.tensor(labels, dtype=torch.float32, device=device))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

            total_loss += float(loss.item())
            steps += 1

        val_auc = eval_cp_auc(val_pairs)
        if val_auc >= best_val_auc:
            best_val_auc = val_auc
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}

        if (epoch + 1) % 5 == 0 or epoch == 0:
            print(f"  CP Epoch {epoch + 1:02d}/20 | Loss: {total_loss / max(1, steps):.4f} | Val AUC: {val_auc:.4f}")

    if best_state:
        model.load_state_dict(best_state)

    test_auc = eval_cp_auc(test_pairs)
    test_fitb = evaluate_fitb(model, splits["test"], items_by_id)
    torch.save(model.state_dict(), MODELS_DIR / "outfit_transformer_cp.pt")
    print(f"CP Test Results -> AUC-ROC: {test_auc:.4f}, FITB Accuracy: {test_fitb:.4f}")

    return model, {
        "train_outfits": len(splits["train"]),
        "val_outfits": len(splits["val"]),
        "test_outfits": len(splits["test"]),
        "val_cp_auc": round(best_val_auc, 4),
        "test_cp_auc": round(test_auc, 4),
        "cp_test_fitb_acc": round(test_fitb, 4),
    }


def train_complementary_retrieval(
    cp_model: OutfitTransformerCompatibility,
    items_by_id: Dict[str, Dict],
    splits: Dict[str, List[Dict]],
    device: torch.device,
) -> Dict:
    print("\n--- Stage 3: Fine-Tuning OutfitTransformer on CIR (Set-Wise Ranking Loss + Curriculum Negatives) ---")
    model = cp_model.to(device)
    criterion = SetWiseOutfitRankingLoss(margin=0.4)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-4, weight_decay=1e-3)

    train_item_ids = [iid for o in splits["train"] for iid in o["item_ids"] if iid in items_by_id]
    by_cat_train = defaultdict(list)
    for iid in train_item_ids:
        by_cat_train[items_by_id[iid]["category"]].append(iid)

    train_queries = []
    for o in splits["train"]:
        ids = [iid for iid in o["item_ids"] if iid in items_by_id]
        if len(ids) < 3:
            continue
        for pos_idx in range(len(ids)):
            pos_id = ids[pos_idx]
            partial = [iid for idx, iid in enumerate(ids) if idx != pos_idx]
            train_queries.append((partial, pos_id))

    rng = random.Random(101)
    num_negatives = 8
    epochs = 12
    best_r10 = -1.0
    best_state = None

    def eval_cir(split_name: str, category_only: bool = True) -> Dict[str, float]:
        model.eval()
        split_outfits = splits[split_name]
        catalog_ids = sorted({iid for o in split_outfits for iid in o["item_ids"] if iid in items_by_id})
        if len(catalog_ids) < 10:
            return {"r@1": 0.0, "r@5": 0.0, "r@10": 0.0, "r@30": 0.0, "cir_fitb_acc": 0.0}

        with torch.no_grad():
            cat_raw = encode_items_dict(model, [items_by_id[iid] for iid in catalog_ids], use_text=(not category_only))
            cat_embs = model.project_candidate_for_cir(cat_raw).cpu().numpy().astype(np.float32)

        index = faiss.IndexFlatIP(cat_embs.shape[1])
        index.add(cat_embs)
        id_to_cat_idx = {iid: idx for idx, iid in enumerate(catalog_ids)}

        r1 = r5 = r10 = r30 = n_q = 0
        fitb_ok = fitb_n = 0

        eval_rng = random.Random(777)
        with torch.no_grad():
            for o in split_outfits:
                ids = [iid for iid in o["item_ids"] if iid in items_by_id]
                if len(ids) < 3:
                    continue
                pos_id = ids[eval_rng.randrange(len(ids))]
                partial = [iid for iid in ids if iid != pos_id]
                pos_item = items_by_id[pos_id]

                partial_emb = encode_items_dict(model, [items_by_id[iid] for iid in partial], use_text=(not category_only)).unsqueeze(0)
                target_tok = model.encode_target_token(
                    target_desc="" if category_only else pos_item.get("text", ""),
                    target_category=pos_item.get("category", ""),
                ).unsqueeze(0)
                q_emb = model.forward_cir(partial_emb, target_tok).cpu().numpy().astype(np.float32)

                k_search = min(len(catalog_ids), 35)
                _, idxs = index.search(q_emb, k_search)
                ranked_ids = [catalog_ids[j] for j in idxs[0] if catalog_ids[j] not in partial]

                if pos_id in ranked_ids[:1]:
                    r1 += 1
                if pos_id in ranked_ids[:5]:
                    r5 += 1
                if pos_id in ranked_ids[:10]:
                    r10 += 1
                if pos_id in ranked_ids[:30]:
                    r30 += 1
                n_q += 1

                same_cat_pool = [iid for iid in catalog_ids if items_by_id[iid]["category"] == pos_item["category"] and iid != pos_id and iid not in partial]
                if len(same_cat_pool) >= 3:
                    choices = [pos_id] + eval_rng.sample(same_cat_pool, 3)
                    c_embs = cat_embs[[id_to_cat_idx[c] for c in choices]]
                    sims = (c_embs @ q_emb.T).squeeze(-1)
                    if int(np.argmax(sims)) == 0:
                        fitb_ok += 1
                    fitb_n += 1

        return {
            "r@1": round(r1 / max(1, n_q), 4),
            "r@5": round(r5 / max(1, n_q), 4),
            "r@10": round(r10 / max(1, n_q), 4),
            "r@30": round(r30 / max(1, n_q), 4),
            "cir_fitb_acc": round(fitb_ok / max(1, fitb_n), 4),
            "queries": n_q,
        }

    batch_size = 24
    for epoch in range(epochs):
        model.train()
        shuffled = list(train_queries)
        rng.shuffle(shuffled)
        stage_hard = epoch >= (epochs // 2)

        total_loss = 0.0
        steps = 0

        for i in range(0, len(shuffled), batch_size):
            batch = shuffled[i : i + batch_size]
            B = len(batch)
            max_len = max(len(p) for p, _ in batch)

            partial_flat = []
            lengths = []
            pos_items = []
            neg_items_flat = []

            for partial_ids, pos_id in batch:
                lengths.append(len(partial_ids))
                for iid in partial_ids:
                    partial_flat.append(items_by_id[iid])
                pos_item = items_by_id[pos_id]
                pos_items.append(pos_item)

                same_cat = [c for c in by_cat_train[pos_item["category"]] if c != pos_id and c not in partial_ids]
                if stage_hard and len(same_cat) >= num_negatives:
                    fine = [c for c in same_cat if items_by_id[c].get("raw_category") == pos_item.get("raw_category")]
                    chosen = (fine[:num_negatives] if len(fine) >= num_negatives else fine + rng.sample(same_cat, num_negatives - len(fine)))
                else:
                    pool = same_cat if len(same_cat) >= num_negatives else [c for c in train_item_ids if c != pos_id]
                    chosen = rng.sample(pool, k=min(num_negatives, len(pool)))
                    while len(chosen) < num_negatives:
                        chosen.append(rng.choice(train_item_ids))
                for nid in chosen:
                    neg_items_flat.append(items_by_id[nid])

            use_txt = rng.random() > 0.5  # Mix category-only and text-conditioned queries
            enc_partial = encode_items_dict(model, partial_flat, use_text=use_txt)
            padded = torch.zeros((B, max_len, model.embed_dim), dtype=torch.float32, device=device)
            pad_mask = torch.ones((B, max_len), dtype=torch.bool, device=device)
            cursor = 0
            for b_idx, length in enumerate(lengths):
                padded[b_idx, :length, :] = enc_partial[cursor : cursor + length]
                pad_mask[b_idx, :length] = False
                cursor += length

            target_tokens = torch.stack([
                model.encode_target_token(p.get("text", "") if use_txt else "", p.get("category", ""))
                for p in pos_items
            ], dim=0)

            target_embs = model.forward_cir(padded, target_tokens, key_padding_mask=pad_mask)
            pos_embs = model.project_candidate_for_cir(encode_items_dict(model, pos_items, use_text=use_txt))
            neg_embs = model.project_candidate_for_cir(encode_items_dict(model, neg_items_flat, use_text=use_txt)).view(B, num_negatives, -1)

            optimizer.zero_grad()
            loss = criterion(target_embs, pos_embs, neg_embs)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

            total_loss += float(loss.item())
            steps += 1

        val_metrics = eval_cir("val", category_only=True)
        if val_metrics["r@10"] >= best_r10:
            best_r10 = val_metrics["r@10"]
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}

        if (epoch + 1) % 4 == 0 or epoch == 0:
            phase = "Curriculum-Hard" if stage_hard else "Curriculum-Base"
            print(
                f"  CIR Epoch {epoch + 1:02d}/{epochs} ({phase}) | Loss: {total_loss / max(1, steps):.4f} "
                f"| Val Cat-CIR R@10: {val_metrics['r@10']:.3f} | Val FITB: {val_metrics['cir_fitb_acc']:.3f}"
            )

    if best_state:
        model.load_state_dict(best_state)

    test_cat_only = eval_cir("test", category_only=True)
    test_text = eval_cir("test", category_only=False)
    torch.save(model.state_dict(), MODELS_DIR / "outfit_transformer_cir.pt")
    print(f"CIR Test (Category Query, Table 6) -> R@1: {test_cat_only['r@1']:.3f}, R@5: {test_cat_only['r@5']:.3f}, R@10: {test_cat_only['r@10']:.3f}, FITB: {test_cat_only['cir_fitb_acc']:.3f}")
    print(f"CIR Test (Image + Text Query)      -> R@1: {test_text['r@1']:.3f}, R@5: {test_text['r@5']:.3f}, R@10: {test_text['r@10']:.3f}, FITB: {test_text['cir_fitb_acc']:.3f}")

    return {
        **test_cat_only,
        "text_conditioned": test_text,
    }


def main():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training OutfitTransformer on Polyvore Outfits using device: {device}")

    items_list, items_by_id, splits = load_polyvore_artifacts()
    cls_metrics = train_category_classifier(items_by_id, splits, device)
    cp_model, cp_metrics = train_compatibility_prediction(items_by_id, splits, device)
    cir_metrics = train_complementary_retrieval(cp_model, items_by_id, splits, device)

    all_metrics = {
        "dataset": "Polyvore Outfits Subset (Marqo/polyvore)",
        "total_items": len(items_list),
        "total_outfits": len(splits["train"]) + len(splits["val"]) + len(splits["test"]),
        "splits": {
            "train_outfits": len(splits["train"]),
            "val_outfits": len(splits["val"]),
            "test_outfits": len(splits["test"]),
        },
        "training_seconds": round(time.time() - t0, 2),
        "category_classifier": cls_metrics,
        "compatibility_prediction": cp_metrics,
        "complementary_item_retrieval": cir_metrics,
        "checkpoints": [
            "models/category_classifier_resnet18.pt",
            "models/outfit_transformer_cp.pt",
            "models/outfit_transformer_cir.pt",
        ],
    }

    (MODELS_DIR / "training_metrics.json").write_text(json.dumps(all_metrics, indent=2), encoding="utf-8")
    print(f"\nAll checkpoints and real test metrics saved to {MODELS_DIR} in {all_metrics['training_seconds']}s!")


if __name__ == "__main__":
    main()
