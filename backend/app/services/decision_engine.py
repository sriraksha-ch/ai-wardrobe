from typing import List, Dict, Any
from .vector_store import vector_store
from .gap_analyzer import (
    gap_analyzer,
    are_colors_compatible,
    are_styles_compatible,
)

TOPS_GROUP = {'tops', 'shirts', 't-shirts', 'blouses'}
LAYERING_GROUP = {'jackets', 'coats', 'blazers', 'sweaters', 'cardigans', 'outerwear'}
BOTTOMS_GROUP = {'bottoms', 'jeans', 'trousers', 'skirts', 'shorts'}
STANDALONE_CATEGORIES = {'dresses', 'traditional wear'}
STANDALONE_KEYWORDS = {
    'dress', 'frock', 'gown', 'jumpsuit', 'romper', 'co-ord', 'coord',
    'full set', 'suit', 'saree', 'lehenga', 'kurta set', 'one-piece', 'one piece', 'set'
}
SHOES_GROUP = {'shoes', 'footwear'}
COMPLIMENT_GROUP = {'shoes', 'footwear', 'bags', 'accessories'}


FOCUS_CATEGORY_MAP = [
    # Standalone / Full Outfits (checked before Tops/Bottoms so 'kurta set' / 'co-ord set' matches full set)
    (('co-ord', 'coord', 'full set', 'two piece', '2 piece', 'kurta set', 'kurti set', 'palazzo set', 'lehenga', 'anarkali', 'salwar', 'saree', 'sari'), 'Traditional Wear'),
    (('frock', 'dress', 'gown', 'maxi', 'midi', 'sundress', 'jumpsuit', 'romper', 'one-piece', 'one piece'), 'Dresses'),
    # Layering / Outerwear
    (('jacket', 'blazer', 'coat', 'trench', 'cardigan', 'shrug', 'overshirt', 'bomber', 'parka', 'windbreaker'), 'Jackets'),
    (('sweater', 'sweatshirt', 'hoodie', 'pullover', 'knitwear', 'jumper'), 'Sweaters'),
    # Footwear & Finishing Accents
    (('sneaker', 'shoe', 'heel', 'boot', 'loafer', 'sandal', 'flat', 'slipper', 'trainer', 'mule', 'wedge', 'footwear'), 'Shoes'),
    (('handbag', 'tote', 'clutch', 'sling bag', 'crossbody', 'backpack', 'satchel', 'purse', 'bag'), 'Bags'),
    (('watch', 'belt', 'sunglasses', 'glasses', 'scarf', 'dupatta', 'cap', 'hat', 'jewelry', 'jewellery', 'necklace', 'earring', 'bracelet', 'accessory', 'accessories'), 'Accessories'),
    # Bottoms
    (('jeans', 'denim pant', 'denim'), 'Jeans'),
    (('trouser', 'pant', 'chino', 'slack', 'cargo', 'jogger', 'palazzo', 'legging', 'culotte', 'bottom'), 'Trousers'),
    (('skirt', 'short'), 'Skirts'),
    # Tops
    (('t-shirt', 'tshirt', 'tee'), 'T-Shirts'),
    (('blouse', 'crop top', 'camisole', 'tank', 'tunic'), 'Blouses'),
    (('shirt', 'kurta', 'kurti', 'polo'), 'Shirts'),
    (('top',), 'Tops'),
]

COLOR_WORDS = {
    'black', 'white', 'blue', 'navy', 'red', 'maroon', 'green', 'olive',
    'yellow', 'pink', 'purple', 'orange', 'brown', 'beige', 'cream',
    'gray', 'grey', 'khaki', 'tan', 'charcoal', 'gold', 'silver', 'teal'
}

STYLE_PHRASES = [
    ('smart casual', 'smart casual'),
    ('streetwear', 'streetwear'),
    ('athleisure', 'athleisure'),
    ('minimalist', 'minimalist'),
    ('vintage', 'vintage'),
    ('casual', 'casual'),
    ('formal', 'formal'),
    ('party', 'party'),
    ('ethnic', 'ethnic'),
]


def parse_focus_item(focus_text: str) -> Dict[str, str]:
    """Extracts intended garment category, subcategory, color, and style from a user's focus prompt."""
    txt = (focus_text or '').strip()
    if not txt:
        return {}
    low = txt.lower()
    out: Dict[str, str] = {'subcategory': txt.title()}

    for keywords, mapped_cat in FOCUS_CATEGORY_MAP:
        if any(kw in low for kw in keywords):
            out['category'] = mapped_cat
            break

    words = [w.strip(",.!?()[]{}") for w in low.split()]
    for w in words:
        if w in COLOR_WORDS:
            out['dominant_color'] = w
            break

    for phrase, mapped_style in STYLE_PHRASES:
        if phrase in low:
            out['style'] = mapped_style
            break
    return out


def _is_standalone_piece(category: str, subcategory: str) -> bool:
    c = category.lower().strip()
    s = subcategory.lower().strip()
    if c in STANDALONE_CATEGORIES:
        return True
    combined = f"{c} {s}"
    return any(kw in combined for kw in STANDALONE_KEYWORDS)


def _match_relation(cand_cat: str, item_cat: str, cand_standalone: bool) -> str:
    """
    Returns 'layering', 'pairing', or '' describing how candidate works with an existing wardrobe item.
    """
    c = cand_cat.lower().strip()
    other = item_cat.lower().strip()

    # Layering: Outerwear over tops/dresses, or tops/dresses under outerwear
    if c in LAYERING_GROUP and (other in TOPS_GROUP or other in STANDALONE_CATEGORIES or other == 'sweaters'):
        if c != other:
            return 'layering'
    if (c in TOPS_GROUP or cand_standalone) and other in LAYERING_GROUP:
        if c != other:
            return 'layering'

    # Complementary outfit pairs & complimenting finishing pieces
    if cand_standalone:
        if other in COMPLIMENT_GROUP:
            return 'pairing'
        return ''

    if c in TOPS_GROUP and (other in BOTTOMS_GROUP or other in COMPLIMENT_GROUP):
        return 'pairing'
    if c in LAYERING_GROUP and (other in BOTTOMS_GROUP or other in COMPLIMENT_GROUP):
        return 'pairing'
    if c in BOTTOMS_GROUP and (other in TOPS_GROUP or other in LAYERING_GROUP or other in COMPLIMENT_GROUP):
        return 'pairing'
    if c in SHOES_GROUP and (other in TOPS_GROUP or other in BOTTOMS_GROUP or other in LAYERING_GROUP or other in STANDALONE_CATEGORIES):
        return 'pairing'
    if c in {'bags', 'accessories'} and (other in TOPS_GROUP or other in BOTTOMS_GROUP or other in LAYERING_GROUP or other in STANDALONE_CATEGORIES or other in SHOES_GROUP):
        return 'pairing'

    return ''


class ShouldIBuyDecisionEngine:
    def evaluate_purchase(
        self,
        candidate: Dict[str, Any],
        wardrobe_items: List[Any]
    ) -> Dict[str, Any]:
        price = float(candidate.get('price') or 0.0)
        wears = max(1, int(candidate.get('expected_wears', 20)))
        category = str(candidate.get('category', 'tops')).lower().strip()
        subcategory = str(candidate.get('subcategory', '')).lower().strip()
        color = str(candidate.get('dominant_color', 'black')).lower().strip()
        style = str(candidate.get('style') or 'casual').lower().strip()
        embedding = candidate.get('embedding')

        focus_parsed = parse_focus_item(str(candidate.get('focus_item') or ''))
        if focus_parsed.get('category'):
            category = focus_parsed['category'].lower().strip()
        if focus_parsed.get('subcategory'):
            subcategory = focus_parsed['subcategory'].lower().strip()
        if focus_parsed.get('dominant_color'):
            color = focus_parsed['dominant_color'].lower().strip()
        if focus_parsed.get('style'):
            style = focus_parsed['style'].lower().strip()

        is_standalone = _is_standalone_piece(category, subcategory)

        # 1. Cost per wear (only applied when price is supplied)
        has_price = price > 0.0
        cpw = round(price / wears, 2) if has_price else 0.0
        if not has_price:
            cpw_score = 70.0
            cpw_text = "Evaluated on wardrobe pairings, layering, and standalone uniqueness."
        elif cpw <= 60.0:
            cpw_score = 95.0
            cpw_text = f"High value utility: ₹{cpw}/wear over {wears} projected wears."
        elif cpw <= 150.0:
            cpw_score = 80.0
            cpw_text = f"Reasonable investment: ₹{cpw}/wear over {wears} planned wears."
        elif cpw <= 300.0:
            cpw_score = 55.0
            cpw_text = f"Moderate cost per wear of ₹{cpw}. Requires consistent rotation."
        else:
            cpw_score = 30.0
            cpw_text = f"High cost per wear of ₹{cpw}. High risk of wardrobe underutilization."

        # 2. Similarity and Duplicate Detection
        similar_count = 0
        similarity_penalty = 0.0

        same_cat_and_color = [
            it for it in wardrobe_items
            if it.category.lower().strip() == category and it.dominant_color.lower().strip() == color
        ]
        similar_count = len(same_cat_and_color)

        if embedding:
            item_dicts = [{'id': it.id, 'category': it.category, 'dominant_color': it.dominant_color, 'embedding': it.embedding} for it in wardrobe_items]
            matches = vector_store.search_similar(embedding, item_dicts, top_k=3, threshold=0.82)
            same_cat_matches = [
                m for m in matches
                if str(m['item'].get('category', '')).lower().strip() == category
            ]
            top_sim = same_cat_matches[0]['similarity'] if same_cat_matches else 0.0
            if top_sim >= 0.88:
                similarity_penalty = 40.0
            elif top_sim >= 0.78:
                similarity_penalty = 25.0
            elif similar_count >= 3:
                similarity_penalty = 30.0
            elif similar_count >= 1:
                similarity_penalty = 15.0
        else:
            if similar_count >= 3:
                similarity_penalty = 35.0
            elif similar_count >= 1:
                similarity_penalty = 15.0

        # 3. Wardrobe Gap Filling
        gap_data = gap_analyzer.analyze_wardrobe(wardrobe_items)
        active_gap_categories = [g['category'].lower() for g in gap_data['gaps']]

        is_gap_category = any(category in g_cat or g_cat in category for g_cat in active_gap_categories) or len(wardrobe_items) == 0
        is_overrepresented = any(category in rep.lower() for rep in gap_data['repeated_categories'])

        gap_score = 50.0
        if is_gap_category:
            gap_score = 95.0
        elif is_overrepresented:
            gap_score = 25.0

        # 4. Real Existing Closet Pairings, Layering & Standalone Check
        paired_items: List[Any] = []
        layering_items: List[Any] = []

        for it in wardrobe_items:
            rel = _match_relation(category, it.category, is_standalone)
            if not rel:
                continue
            color_ok = are_colors_compatible(color, getattr(it, 'dominant_color', ''))
            style_ok = are_styles_compatible(style, getattr(it, 'style', 'casual'))
            if color_ok and style_ok:
                if rel == 'layering':
                    layering_items.append(it)
                else:
                    paired_items.append(it)

        total_matches = len(paired_items) + len(layering_items)

        if is_standalone:
            # Unique dress / frock / full set does not depend on top/bottom pairings
            new_outfits = max(1, 1 + total_matches)
            if similar_count <= 1 and similarity_penalty < 30.0:
                gap_score = max(gap_score, 85.0)
                outfit_expansion_score = 90.0
            else:
                outfit_expansion_score = min(100.0, max(1, total_matches) * 15.0)
        elif len(wardrobe_items) == 0:
            new_outfits = 1
            outfit_expansion_score = 75.0
        else:
            new_outfits = max(1, total_matches) if total_matches > 0 else 0
            outfit_expansion_score = min(100.0, max(1, total_matches) * 15.0)

        # Composite Decision Index (0 to 100)
        if has_price:
            final_index = (
                0.30 * gap_score +
                0.25 * outfit_expansion_score +
                0.25 * cpw_score -
                0.20 * similarity_penalty
            )
        else:
            final_index = (
                0.35 * gap_score +
                0.45 * outfit_expansion_score -
                0.20 * similarity_penalty
            )
        final_index = max(10.0, min(98.0, final_index))

        # Verdict & Explanation
        if final_index >= 66.0:
            decision = "BUY"
            if is_standalone:
                extra = f" Also layers/compliments {total_matches} item(s) in your closet." if total_matches > 0 else ""
                reason = f"Unique standalone {subcategory or category} — ready to wear on its own without needing a top/bottom pair.{extra}"
            elif is_gap_category:
                reason = f"Excellent wardrobe addition. Fills an active {category} gap and connects with {len(paired_items)} pairing(s) and {len(layering_items)} layering piece(s) in your closet."
            else:
                reason = f"Recommended buy. Matches with {len(paired_items)} pairing/complimenting piece(s) and {len(layering_items)} layering option(s) from your wardrobe."
        elif final_index >= 46.0:
            decision = "MAYBE"
            if is_standalone and (similar_count > 0 or similarity_penalty >= 25.0):
                reason = f"You already own {similar_count} similar {color} {category} piece(s). Buy only if this silhouette feels distinct."
            elif similar_count > 0 or similarity_penalty >= 25.0:
                reason = f"Pairs with {len(paired_items)} item(s) and layers with {len(layering_items)}, though you already own {similar_count} similar {color} {category} piece(s)."
            else:
                reason = f"Moderate fit. Connects with {len(paired_items)} pairing(s) and {len(layering_items)} layering piece(s) in your wardrobe."
        else:
            decision = "SKIP"
            if similar_count >= 2 or similarity_penalty >= 30.0:
                reason = f"Skip this purchase. You already own {similar_count} highly similar {color} {category} items, creating redundant clutter."
            elif has_price:
                reason = f"Skip recommended. High cost-per-wear (₹{cpw}) and limited wardrobe compatibility ({total_matches} matches)."
            else:
                reason = f"Skip recommended. Limited compatibility with your existing closet ({total_matches} matching/layering pieces)."

        return {
            'decision': decision,
            'reason': reason,
            'cost_per_wear': cpw,
            'new_outfit_estimate': new_outfits,
            'similar_count': similar_count,
            'similar_items': [],
            'is_standalone_piece': is_standalone,
            'paired_items': paired_items[:12],
            'layering_items': layering_items[:12],
            'gap_filling_score': gap_score,
            'similarity_penalty': similarity_penalty,
            'factor_breakdown': {
                'cpw_text': cpw_text,
                'composite_index': round(final_index, 1),
                'gap_score': gap_score,
                'outfit_expansion_score': outfit_expansion_score,
                'cpw_score': cpw_score,
                'similarity_penalty': similarity_penalty,
                'pairing_count': len(paired_items),
                'layering_count': len(layering_items),
                'is_standalone': is_standalone
            }
        }

decision_engine = ShouldIBuyDecisionEngine()
