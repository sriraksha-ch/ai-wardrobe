from typing import Any, Dict, List, Tuple
import faiss
import numpy as np
import torch

from ml.models.attention import load_trained_outfit_transformer

_cp_model, _is_cp_trained = load_trained_outfit_transformer(prefer_cir=False)
_cir_model, _is_cir_trained = load_trained_outfit_transformer(prefer_cir=True)
_transformer_model = _cp_model
_is_trained_ckpt = _is_cp_trained


def reload_transformer_model():
    global _cp_model, _is_cp_trained, _cir_model, _is_cir_trained, _transformer_model, _is_trained_ckpt
    _cp_model, _is_cp_trained = load_trained_outfit_transformer(prefer_cir=False)
    _cir_model, _is_cir_trained = load_trained_outfit_transformer(prefer_cir=True)
    _transformer_model = _cp_model
    _is_trained_ckpt = _is_cp_trained


# Color harmony palettes
NEUTRALS = {"black", "white", "gray", "beige", "cream", "navy", "brown"}

COMPLEMENTARY_PAIRS = {
    "blue": {"orange", "beige", "brown", "cream", "white"},
    "red": {"green", "white", "black", "gray", "navy"},
    "green": {"red", "beige", "brown", "white", "black"},
    "yellow": {"purple", "blue", "navy", "black", "gray"},
    "purple": {"yellow", "beige", "white", "gray"},
    "olive": {"cream", "beige", "white", "black", "brown"},
    "pink": {"gray", "white", "navy", "beige", "black"},
    "maroon": {"cream", "beige", "gold", "white", "black"},
}


def evaluate_color_harmony(colors: List[str]) -> Tuple[float, List[str]]:
    """Evaluates color coordination using fashion color harmony rules."""
    cleaned = [str(c).lower().strip() for c in colors if c and str(c).lower() != "unknown"]
    if not cleaned:
        return 75.0, ["Standard neutral baseline applied."]

    unique_colors = list(set(cleaned))
    accent_colors = [c for c in cleaned if c not in NEUTRALS]
    explanations = []

    if len(unique_colors) == 1:
        explanations.append(f"Clean monochromatic palette centered on {unique_colors[0]}.")
        return 88.0, explanations

    if len(accent_colors) <= 1:
        if accent_colors:
            explanations.append(f"Balanced styling: Grounded neutrals with a single pop of {accent_colors[0]}.")
            return 92.0, explanations
        explanations.append("Sophisticated all-neutral ensemble with effortless coordination.")
        return 90.0, explanations

    if len(accent_colors) == 2:
        c1, c2 = accent_colors[0], accent_colors[1]
        if c2 in COMPLEMENTARY_PAIRS.get(c1, set()) or c1 in COMPLEMENTARY_PAIRS.get(c2, set()):
            explanations.append(f"Complementary color harmony between {c1} and {c2}.")
            return 86.0, explanations
        explanations.append(f"Vibrant dual-accent styling ({c1} + {c2}) grounded with wardrobe staples.")
        return 72.0, explanations

    explanations.append("Multi-color styling: High visual energy across outfit elements.")
    return 65.0, explanations


def evaluate_structure(categories: List[str]) -> Tuple[float, List[str]]:
    """Evaluates outfit completeness and topology."""
    cats = [str(c).lower().strip() for c in categories]
    has_top = any(c in cats for c in ["tops", "shirts", "t-shirts", "blouses", "sweaters", "jackets"])
    has_bottom = any(c in cats for c in ["bottoms", "jeans", "trousers", "skirts"])
    has_dress = "dresses" in cats
    has_traditional = "traditional wear" in cats
    has_shoes = "shoes" in cats
    has_acc = any(c in cats for c in ["bags", "accessories"])

    explanations = []
    if (has_top and has_bottom) or has_dress or has_traditional:
        if has_shoes:
            explanations.append("Complete structured silhouette with matched footwear.")
            if has_acc:
                explanations.append("Polished with complementary accessories.")
                return 95.0, explanations
            return 90.0, explanations
        explanations.append("Balanced core silhouette (Top + Bottom/Dress).")
        return 82.0, explanations

    explanations.append("Incomplete core structure: consider pairing top with appropriate bottom.")
    return 60.0, explanations


def score_outfit(items: List[Dict[str, Any]], target_occasion: str = "", target_style: str = "") -> Dict[str, Any]:
    """
    Computes Compatibility Prediction (CP) using the OutfitTransformer `x_outfit` token
    combined with fashion color harmony, structural completeness, and occasion cohesion.
    """
    if not items:
        return {
            "overall_score": 50.0,
            "attention_score": 50.0,
            "color_score": 50.0,
            "structure_score": 50.0,
            "explanations": ["No items provided for scoring."],
        }

    item_vectors = [_transformer_model.encode_item(item) for item in items]
    item_seq = torch.stack(item_vectors).unsqueeze(0)

    with torch.no_grad():
        raw_attn_score, attn_weights = _transformer_model.forward_cp(item_seq, return_logits=False)
        attention_score = round(float(raw_attn_score.item()) * 100.0, 1)
        weights_matrix = attn_weights.squeeze(0).cpu().numpy().tolist()

    colors = [item.get("dominant_color", "") for item in items]
    color_score, color_reasons = evaluate_color_harmony(colors)

    cats = [item.get("category", "") for item in items]
    structure_score, structure_reasons = evaluate_structure(cats)

    occasion_score = 80.0
    occasion_reasons = []
    if target_occasion:
        occ_matches = sum(1 for it in items if str(it.get("occasion", "")).lower() == target_occasion.lower())
        if occ_matches >= 2:
            occasion_score = 95.0
            occasion_reasons.append(f"Curated specifically for {target_occasion}.")
        elif occ_matches >= 1:
            occasion_score = 85.0
            occasion_reasons.append(f"Features key items appropriate for {target_occasion}.")

    if target_style:
        style_matches = sum(1 for it in items if str(it.get("style", "")).lower() == target_style.lower())
        if style_matches >= 2:
            occasion_reasons.append(f"Consistent with your preferred {target_style} aesthetic.")

    overall_score = round(
        0.40 * attention_score + 0.30 * color_score + 0.20 * structure_score + 0.10 * occasion_score,
        1,
    )
    overall_score = max(35.0, min(98.5, overall_score))

    all_explanations = []
    all_explanations.extend(color_reasons)
    all_explanations.extend(structure_reasons)
    all_explanations.extend(occasion_reasons)
    ckpt_label = "Polyvore-trained OutfitTransformer" if _is_trained_ckpt else "OutfitTransformer"
    all_explanations.append(f"{ckpt_label} self-attention rated global outfit affinity at {attention_score}%.")

    return {
        "overall_score": overall_score,
        "attention_score": attention_score,
        "color_score": round(color_score, 1),
        "structure_score": round(structure_score, 1),
        "occasion_score": round(occasion_score, 1),
        "explanations": all_explanations,
        "attention_matrix": weights_matrix,
        "trained_checkpoint": _is_trained_ckpt,
    }


TOP_GROUP = {"tops", "shirts", "t-shirts", "blouses", "sweaters"}
OUTERWEAR_GROUP = {"jackets"}
BOTTOM_GROUP = {"bottoms", "jeans", "trousers", "skirts"}
DRESS_GROUP = {"dresses", "traditional wear"}
SHOES_GROUP = {"shoes"}
BAG_GROUP = {"bags"}
ACC_GROUP = {"accessories"}

SAME_SLOT_FAMILIES = [TOP_GROUP, BOTTOM_GROUP, DRESS_GROUP, OUTERWEAR_GROUP, SHOES_GROUP, BAG_GROUP, ACC_GROUP]
CASUAL_STYLE_SET = {"casual", "smart casual", "streetwear", "athleisure", "minimalist", "vintage"}
FORMAL_STYLE_SET = {"formal", "smart casual", "minimalist"}
PARTY_STYLE_SET = {"party", "smart casual", "casual", "ethnic"}


def _get_slot_family(cat: str):
    c = (cat or "").lower().strip()
    for grp in SAME_SLOT_FAMILIES:
        if c in grp:
            return grp
    return {c}


def _styles_compatible(s1: str, s2: str) -> bool:
    a, b = (s1 or "casual").lower().strip(), (s2 or "casual").lower().strip()
    if a == b:
        return True
    for fam in (CASUAL_STYLE_SET, FORMAL_STYLE_SET, PARTY_STYLE_SET):
        if a in fam and b in fam:
            return True
    return False


def retrieve_complementary_items(
    partial_outfit: List[Dict[str, Any]],
    candidate_items: List[Dict[str, Any]],
    target_description: str = "",
    target_category: str = "",
    top_k: int = 6,
) -> List[Dict[str, Any]]:
    """
    Implements OutfitTransformer Complementary Item Retrieval (CIR, Paper Section 3.2):
    - Strictly filters candidates by requested garment type/slot (or missing complementary
      slots relative to `partial_outfit`) and color/style compatibility — never falling
      back to random mismatched categories.
    """
    if not candidate_items:
        return []

    partial_ids = {c.get("id") for c in partial_outfit if c.get("id") is not None}
    pool = [c for c in candidate_items if c.get("id") not in partial_ids]
    if not pool:
        return []

    partial_cats = {str(p.get("category", "")).lower().strip() for p in partial_outfit}
    has_top = bool(partial_cats & TOP_GROUP)
    has_bottom = bool(partial_cats & BOTTOM_GROUP)
    has_dress = bool(partial_cats & DRESS_GROUP)
    has_jacket = bool(partial_cats & OUTERWEAR_GROUP)
    has_shoes = bool(partial_cats & SHOES_GROUP)
    has_bag = bool(partial_cats & BAG_GROUP)
    has_acc = bool(partial_cats & ACC_GROUP)

    if target_category and target_category.strip():
        tc_low = target_category.lower().strip()
        # 1. Exact category match first
        exact = [c for c in pool if str(c.get("category", "")).lower().strip() == tc_low]
        if exact:
            filtered_candidates = exact
        else:
            # 2. Same garment slot family only (e.g., Shirts -> Blouses/Tops; Trousers -> Jeans)
            target_family = _get_slot_family(tc_low)
            filtered_candidates = [
                c for c in pool if str(c.get("category", "")).lower().strip() in target_family
            ]
    else:
        # "Any Complementary Piece": ONLY allow missing slots that genuinely pair with partial_outfit
        allowed_cats = set()
        if has_dress:
            # Dresses pair with outerwear, shoes, bags, accessories (never tops/bottoms/dresses)
            if not has_shoes:
                allowed_cats |= SHOES_GROUP
            if not has_bag:
                allowed_cats |= BAG_GROUP
            if not has_jacket:
                allowed_cats |= OUTERWEAR_GROUP
            if not has_acc:
                allowed_cats |= ACC_GROUP
        elif has_top and has_bottom:
            if not has_shoes:
                allowed_cats |= SHOES_GROUP
            if not has_jacket:
                allowed_cats |= OUTERWEAR_GROUP
            if not has_bag:
                allowed_cats |= BAG_GROUP
            if not has_acc:
                allowed_cats |= ACC_GROUP
        elif has_top:
            allowed_cats |= BOTTOM_GROUP | SHOES_GROUP | OUTERWEAR_GROUP | BAG_GROUP | ACC_GROUP
        elif has_bottom:
            allowed_cats |= TOP_GROUP | SHOES_GROUP | OUTERWEAR_GROUP | BAG_GROUP | ACC_GROUP
        elif has_jacket:
            allowed_cats |= TOP_GROUP | BOTTOM_GROUP | DRESS_GROUP | SHOES_GROUP | BAG_GROUP
        elif has_shoes or has_bag or has_acc:
            allowed_cats |= TOP_GROUP | BOTTOM_GROUP | DRESS_GROUP | OUTERWEAR_GROUP
        else:
            allowed_cats |= TOP_GROUP | BOTTOM_GROUP | DRESS_GROUP | SHOES_GROUP

        filtered_candidates = [
            c for c in pool if str(c.get("category", "")).lower().strip() in allowed_cats
        ]

    if not filtered_candidates:
        return []

    # Style coherence filter: avoid mixing incompatible styles (e.g. athleisure into formal)
    if partial_outfit:
        style_filtered = [
            c for c in filtered_candidates
            if all(_styles_compatible(str(c.get("style", "casual")), str(p.get("style", "casual"))) for p in partial_outfit)
        ]
        if style_filtered:
            filtered_candidates = style_filtered

    with torch.no_grad():
        if partial_outfit:
            p_seq = torch.stack([_cir_model.encode_item(it) for it in partial_outfit]).unsqueeze(0)
        else:
            p_seq = torch.zeros((1, 1, _cir_model.embed_dim), dtype=torch.float32)

        target_tok = _cir_model.encode_target_token(
            target_desc=target_description,
            target_category=target_category,
        ).unsqueeze(0)
        query_emb = _cir_model.forward_cir(p_seq, target_tok).cpu().numpy().astype(np.float32)

        cand_raw = torch.stack([_cir_model.encode_item(c) for c in filtered_candidates])
        cand_embs = _cir_model.project_candidate_for_cir(cand_raw).cpu().numpy().astype(np.float32)

    index = faiss.IndexFlatIP(cand_embs.shape[1])
    index.add(cand_embs)
    k = min(top_k, len(filtered_candidates))
    sims, idxs = index.search(query_emb, k)

    results = []
    for sim_val, c_idx in zip(sims[0], idxs[0]):
        if c_idx < 0:
            continue
        cand = filtered_candidates[int(c_idx)]
        cp_eval = score_outfit(partial_outfit + [cand], target_style=cand.get("style", ""))
        cir_similarity_pct = round(float((sim_val + 1.0) * 50.0), 1)
        blended_score = round(0.45 * cir_similarity_pct + 0.55 * cp_eval["overall_score"], 1)

        reasons = [
            f"Matches requested {cand.get('category', 'piece')} slot ({cir_similarity_pct}% Target-Token affinity).",
            *cp_eval["explanations"][:2],
        ]
        results.append({
            "item": cand,
            "cir_similarity_pct": cir_similarity_pct,
            "compatibility_score": blended_score,
            "reasons": reasons,
        })

    results.sort(key=lambda x: x["compatibility_score"], reverse=True)
    return results

