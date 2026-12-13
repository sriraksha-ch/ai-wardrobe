import itertools
import json
from typing import List, Dict, Any, Optional
from .ml_client import ml_client

TOP_CATEGORIES = {'tops', 'shirts', 't-shirts', 'blouses', 'sweaters'}
OUTERWEAR_CATEGORIES = {'jackets'}
BOTTOM_CATEGORIES = {'bottoms', 'jeans', 'trousers', 'skirts'}
DRESS_CATEGORIES = {'dresses', 'traditional wear'}
SHOES_CATEGORIES = {'shoes'}
ACCESSORY_CATEGORIES = {'bags', 'accessories'}


def item_to_dict(it) -> Dict[str, Any]:
    emb = it.embedding
    if isinstance(emb, str):
        try:
            emb = json.loads(emb)
        except Exception:
            emb = []
    return {
        'id': it.id,
        'category': it.category.lower(),
        'subcategory': it.subcategory,
        'dominant_color': it.dominant_color.lower(),
        'dominant_hex': it.dominant_hex,
        'style': it.style.lower(),
        'occasion': it.occasion.lower(),
        'season': it.season.lower(),
        'image_path': it.image_path,
        'wear_count': it.wear_count,
        'embedding': emb
    }


class RecommendationEngine:
    async def generate_outfits(
        self,
        wardrobe_items: List[Any],
        occasion: str = "casual outing",
        season: str = "all-season",
        style: str = "casual",
        description: str = "",
        anchor_item_id: Optional[int] = None,
        max_results: int = 2
    ) -> List[Dict[str, Any]]:
        if not wardrobe_items:
            return []

        item_dicts = [item_to_dict(it) for it in wardrobe_items]
        id_to_model = {it.id: it for it in wardrobe_items}

        anchor = None
        if anchor_item_id:
            anchor = next((it for it in item_dicts if it['id'] == anchor_item_id), None)

        desc_tokens = [
            w.strip().lower()
            for w in (description or "").replace(",", " ").split()
            if len(w.strip()) >= 3
        ]

        # Prioritize items matching season/occasion/style/description before sampling
        def item_relevance(it: Dict[str, Any]) -> float:
            rel = 0.0
            if season and season != "all-season" and it['season'] in (season.lower(), "all-season"):
                rel += 1.0
            if occasion and (occasion.lower() in it['occasion'] or it['occasion'] in occasion.lower()):
                rel += 2.0
            if style and (style.lower() in it['style'] or it['style'] in style.lower()):
                rel += 2.0
            haystack = f"{it['category']} {it['subcategory']} {it['dominant_color']} {it['style']} {it['occasion']}".lower()
            for tok in desc_tokens:
                if tok in haystack:
                    rel += 3.0
            return rel

        item_dicts.sort(key=item_relevance, reverse=True)

        # Categorize
        tops = [it for it in item_dicts if it['category'] in TOP_CATEGORIES]
        outerwear = [it for it in item_dicts if it['category'] in OUTERWEAR_CATEGORIES]
        bottoms = [it for it in item_dicts if it['category'] in BOTTOM_CATEGORIES]
        dresses = [it for it in item_dicts if it['category'] in DRESS_CATEGORIES]
        shoes = [it for it in item_dicts if it['category'] in SHOES_CATEGORIES]
        accessories = [it for it in item_dicts if it['category'] in ACCESSORY_CATEGORIES]

        # If user has jackets but no tops, treat outerwear as top candidates
        effective_tops = tops if tops else outerwear

        candidate_outfits = []

        # 1. Dress + Shoes (+ Bag/Jacket)
        dress_candidates = []
        if dresses:
            sampled_shoes = shoes[:2] if shoes else [None]
            sampled_accs = accessories[:2] if accessories else [None]
            for d in dresses[:3]:
                for idx_s, sh in enumerate(sampled_shoes):
                    combo = [d]
                    if sh:
                        combo.append(sh)
                    if sampled_accs[idx_s % len(sampled_accs)]:
                        combo.append(sampled_accs[idx_s % len(sampled_accs)])
                    dress_candidates.append(combo)

        # 2. Diverse Top + Bottom + Shoes (+ optional Jacket or Bag)
        tb_candidates = []
        if effective_tops and bottoms:
            sampled_tops = effective_tops[:5]
            sampled_bottoms = bottoms[:4]
            sampled_shoes = shoes[:2] if shoes else [None]
            sampled_accs = accessories[:2] if accessories else [None]

            for t, b in itertools.product(sampled_tops, sampled_bottoms):
                for idx_s, sh in enumerate(sampled_shoes):
                    combo = [t, b]
                    if sh:
                        combo.append(sh)
                    if outerwear and idx_s == 0 and any(k in f"{occasion} {style} {season} {description}".lower() for k in ['work', 'office', 'formal', 'blazer', 'jacket', 'coat', 'winter', 'smart', 'layer']):
                        combo.append(outerwear[0])
                    elif sampled_accs[idx_s % len(sampled_accs)]:
                        combo.append(sampled_accs[idx_s % len(sampled_accs)])
                    tb_candidates.append(combo)

        # Combine and prioritize candidates matching occasion/style/description before scoring top 24
        candidate_outfits = tb_candidates + dress_candidates
        if anchor:
            candidate_outfits = [
                combo for combo in candidate_outfits
                if any(it['id'] == anchor['id'] for it in combo)
            ]
            if not candidate_outfits:
                others = [it for it in item_dicts if it['id'] != anchor['id']][:3]
                candidate_outfits = [[anchor] + others]

        if not candidate_outfits:
            if len(item_dicts) >= 2:
                candidate_outfits.append(item_dicts[:min(4, len(item_dicts))])
            else:
                candidate_outfits.append(item_dicts)

        def combo_prior(c: List[Dict[str, Any]]) -> float:
            # Prefer combos aligned with user prompt/occasion/style while keeping diversity
            s = sum(item_relevance(it) for it in c)
            if desc_tokens:
                txt = " ".join(
                    f"{it['category']} {it['subcategory']} {it['dominant_color']} {it['style']} {it['occasion']}".lower()
                    for it in c
                )
                s += sum(3.5 for tok in desc_tokens if tok in txt)
            return s

        candidate_outfits.sort(key=combo_prior, reverse=True)

        # Score top diverse candidate combinations using ML service
        scored_outfits = []
        for combo in candidate_outfits[:24]:
            score_data = await ml_client.score_compatibility(
                items=combo,
                target_occasion=occasion,
                target_style=style
            )

            rel_bonus = sum(item_relevance(it) for it in combo)
            desc_hits = 0
            if desc_tokens:
                combo_text = " ".join(
                    f"{it['category']} {it['subcategory']} {it['dominant_color']} {it['style']} {it['occasion']}".lower()
                    for it in combo
                )
                desc_hits = sum(1 for tok in desc_tokens if tok in combo_text)

            final_score = min(98.5, round(score_data['overall_score'] + min(9.0, desc_hits * 3.0 + rel_bonus * 0.8), 1))
            explanations = list(score_data.get('explanations', [
                "Coordinates visual features and silhouette balance.",
                "Optimized for your selected style and occasion."
            ]))
            if desc_hits > 0:
                explanations.insert(0, f"Tailored to your taste preference (\"{description.strip()}\").")

            model_items = [id_to_model[it['id']] for it in combo if it['id'] in id_to_model]
            scored_outfits.append({
                'name': f"{occasion.title()} Ensemble",
                'occasion': occasion,
                'season': season,
                'style': style,
                'compatibility_score': final_score,
                'attention_score': score_data['attention_score'],
                'color_score': score_data.get('color_score', 80.0),
                'structure_score': score_data.get('structure_score', 85.0),
                'items': model_items,
                'explanation': explanations
            })

        scored_outfits.sort(key=lambda x: x['compatibility_score'], reverse=True)

        # Pick Top 2 highest-percentage outfits with distinct primary garments (top/dress)
        top_diverse = []
        used_primary_ids = set()
        for outfit in scored_outfits:
            primary_ids = {
                it.id for it in outfit['items']
                if it.category.lower() in (TOP_CATEGORIES | DRESS_CATEGORIES)
            }
            if not primary_ids or not (primary_ids & used_primary_ids):
                used_primary_ids |= primary_ids
                top_diverse.append(outfit)
                if len(top_diverse) >= max_results:
                    break

        # Fallback if all candidates share the same single top/dress
        if len(top_diverse) < max_results:
            seen_sigs = {tuple(sorted(it.id for it in o['items'])) for o in top_diverse}
            for outfit in scored_outfits:
                sig = tuple(sorted(it.id for it in outfit['items']))
                if sig not in seen_sigs:
                    seen_sigs.add(sig)
                    top_diverse.append(outfit)
                    if len(top_diverse) >= max_results:
                        break

        return top_diverse

    async def get_complementary_items(
        self,
        target_item: Any,
        all_wardrobe_items: List[Any],
        limit: int = 6
    ) -> List[Dict[str, Any]]:
        """Retrieves items from strictly complementary categories matching color & style."""
        from .gap_analyzer import are_categories_compatible, are_colors_compatible, are_styles_compatible

        target_dict = item_to_dict(target_item)
        candidates = []
        for it in all_wardrobe_items:
            if it.id == target_item.id:
                continue
            it_dict = item_to_dict(it)
            if not are_categories_compatible(target_dict['category'], it_dict['category']):
                continue
            if not are_colors_compatible(target_dict['dominant_color'], it_dict['dominant_color']):
                continue
            if not are_styles_compatible(target_dict['style'], it_dict['style']):
                continue
            candidates.append((it, it_dict))

        results = []
        for model_it, cand_dict in candidates[:15]:
            score_data = await ml_client.score_compatibility(
                items=[target_dict, cand_dict],
                target_occasion=target_dict.get('occasion', 'casual')
            )
            results.append({
                'item': model_it,
                'compatibility_score': score_data['overall_score'],
                'reasons': score_data.get('explanations', [])
            })

        results.sort(key=lambda x: x['compatibility_score'], reverse=True)
        return results[:limit]


recommendation_engine = RecommendationEngine()
