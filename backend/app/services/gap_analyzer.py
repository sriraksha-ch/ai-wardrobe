from collections import Counter
from typing import List, Dict, Any, Set

NEUTRAL_COLORS: Set[str] = {
    'black', 'white', 'gray', 'grey', 'navy', 'beige', 'brown',
    'cream', 'denim', 'khaki', 'tan', 'charcoal', 'off-white', 'silver'
}

COLOR_HARMONY: Dict[str, Set[str]] = {
    'blue': {'white', 'gray', 'grey', 'black', 'beige', 'brown', 'tan', 'orange', 'yellow', 'cream', 'denim', 'navy'},
    'navy': {'white', 'gray', 'grey', 'beige', 'brown', 'tan', 'red', 'yellow', 'pink', 'cream', 'denim', 'khaki'},
    'red': {'black', 'white', 'gray', 'grey', 'navy', 'denim', 'beige', 'cream', 'brown'},
    'green': {'white', 'black', 'beige', 'navy', 'brown', 'tan', 'gray', 'grey', 'cream', 'denim'},
    'olive': {'white', 'black', 'beige', 'navy', 'brown', 'tan', 'cream', 'denim', 'black'},
    'yellow': {'blue', 'navy', 'black', 'white', 'gray', 'grey', 'denim', 'brown'},
    'pink': {'gray', 'grey', 'white', 'navy', 'black', 'denim', 'beige', 'brown', 'cream'},
    'purple': {'gray', 'grey', 'white', 'black', 'navy', 'beige', 'cream'},
    'orange': {'blue', 'navy', 'black', 'white', 'gray', 'grey', 'brown', 'denim'},
    'brown': {'white', 'beige', 'cream', 'navy', 'blue', 'black', 'denim', 'green'},
}

COMPLEMENTARY_PAIRS: Dict[str, Set[str]] = {
    'tops': {'bottoms', 'jeans', 'trousers', 'skirts', 'jackets', 'sweaters', 'shoes'},
    'shirts': {'bottoms', 'jeans', 'trousers', 'skirts', 'jackets', 'sweaters', 'shoes'},
    't-shirts': {'bottoms', 'jeans', 'trousers', 'skirts', 'jackets', 'shoes'},
    'blouses': {'bottoms', 'jeans', 'trousers', 'skirts', 'jackets', 'shoes'},
    'sweaters': {'bottoms', 'jeans', 'trousers', 'skirts', 'jackets', 'shoes'},
    'jackets': {'tops', 'shirts', 't-shirts', 'blouses', 'bottoms', 'jeans', 'trousers', 'skirts', 'shoes'},
    'jeans': {'tops', 'shirts', 't-shirts', 'blouses', 'sweaters', 'jackets', 'shoes'},
    'trousers': {'tops', 'shirts', 't-shirts', 'blouses', 'sweaters', 'jackets', 'shoes'},
    'bottoms': {'tops', 'shirts', 't-shirts', 'blouses', 'sweaters', 'jackets', 'shoes'},
    'skirts': {'tops', 'shirts', 'blouses', 'sweaters', 'jackets', 'shoes'},
    'dresses': {'jackets', 'shoes', 'bags', 'accessories'},
    'traditional wear': {'shoes', 'accessories', 'jackets'},
    'shoes': {'tops', 'bottoms', 'jeans', 'trousers', 'dresses', 'jackets', 'skirts'},
    'bags': {'dresses', 'tops', 'bottoms', 'jackets'},
    'accessories': {'tops', 'dresses', 'jackets'}
}

def are_colors_compatible(c1: str, c2: str) -> bool:
    c1 = (c1 or '').lower().strip()
    c2 = (c2 or '').lower().strip()
    if not c1 or not c2:
        return True
    if c1 == c2:
        return True
    if c1 in NEUTRAL_COLORS or c2 in NEUTRAL_COLORS:
        return True
    if c1 in COLOR_HARMONY and c2 in COLOR_HARMONY[c1]:
        return True
    if c2 in COLOR_HARMONY and c1 in COLOR_HARMONY[c2]:
        return True
    return False

def are_categories_compatible(cat1: str, cat2: str) -> bool:
    c1 = (cat1 or '').lower().strip()
    c2 = (cat2 or '').lower().strip()
    if c1 == c2:
        return False
    allowed = COMPLEMENTARY_PAIRS.get(c1, set())
    return c2 in allowed

def are_styles_compatible(s1: str, s2: str) -> bool:
    s1 = (s1 or 'casual').lower().strip()
    s2 = (s2 or 'casual').lower().strip()
    if s1 == s2:
        return True
    CASUAL_FAMILY = {'casual', 'smart casual', 'streetwear', 'athleisure', 'minimalist', 'vintage'}
    FORMAL_FAMILY = {'formal', 'smart casual', 'minimalist'}
    if s1 in CASUAL_FAMILY and s2 in CASUAL_FAMILY:
        return True
    if s1 in FORMAL_FAMILY and s2 in FORMAL_FAMILY:
        return True
    return False

def check_pairing(item_a: Any, item_b: Any) -> bool:
    if getattr(item_a, 'id', None) == getattr(item_b, 'id', None):
        return False
    cat_ok = are_categories_compatible(getattr(item_a, 'category', ''), getattr(item_b, 'category', ''))
    if not cat_ok:
        return False
    color_ok = are_colors_compatible(getattr(item_a, 'dominant_color', ''), getattr(item_b, 'dominant_color', ''))
    if not color_ok:
        return False
    style_ok = are_styles_compatible(getattr(item_a, 'style', 'casual'), getattr(item_b, 'style', 'casual'))
    return style_ok


class WardrobeGapAnalyzer:
    def compute_item_matches(self, items: List[Any]) -> Dict[int, int]:
        """Calculates pairwise valid matches for every item in the given list."""
        match_map = {it.id: 0 for it in items}
        n = len(items)
        for i in range(n):
            for j in range(i + 1, n):
                if check_pairing(items[i], items[j]):
                    match_map[items[i].id] += 1
                    match_map[items[j].id] += 1
        return match_map

    def analyze_wardrobe(self, items: List[Any]) -> Dict[str, Any]:
        total_items = len(items)
        if total_items == 0:
            return {
                'total_items': 0,
                'category_counts': {},
                'color_counts': {},
                'gaps': [{
                    'category': 'Wardrobe Empty',
                    'message': 'Your digital wardrobe has no items yet.',
                    'severity': 'high',
                    'recommendation': 'Upload your daily staples (tops, jeans, shoes) to unlock AI gap analysis.'
                }],
                'repeated_categories': [],
                'repeated_colors': [],
                'underused_items': [],
                'isolated_items': [],
                'versatile_items': [],
                'total_outfit_combinations': 0,
                'average_matches_per_item': 0.0
            }

        categories = [it.category.lower().strip() for it in items]
        colors = [it.dominant_color.lower().strip() for it in items]
        
        cat_counts = dict(Counter(categories))
        color_counts = dict(Counter(colors))

        gaps = []
        repeated_categories = []
        repeated_colors = []

        # 1. Missing Core Categories
        has_tops = any(c in cat_counts for c in ['tops', 'shirts', 't-shirts', 'blouses'])
        has_bottoms = any(c in cat_counts for c in ['bottoms', 'jeans', 'trousers', 'skirts'])
        has_shoes = 'shoes' in cat_counts
        has_dresses = 'dresses' in cat_counts
        has_jackets = any(c in cat_counts for c in ['jackets', 'sweaters'])

        tops_count = sum(cat_counts.get(c, 0) for c in ['tops', 'shirts', 't-shirts', 'blouses'])
        bottoms_count = sum(cat_counts.get(c, 0) for c in ['bottoms', 'jeans', 'trousers', 'skirts'])

        if not has_bottoms and not has_dresses:
            gaps.append({
                'category': 'Bottoms',
                'message': f"You have {tops_count} tops but 0 bottoms recorded.",
                'severity': 'high',
                'recommendation': 'Add versatile neutral trousers or denim jeans to unlock full outfit generation.'
            })
        elif bottoms_count < tops_count * 0.3 and tops_count >= 4:
            gaps.append({
                'category': 'Bottoms Imbalance',
                'message': f"Ratio imbalance: {tops_count} tops to only {bottoms_count} bottoms.",
                'severity': 'medium',
                'recommendation': 'Invest in 1-2 core bottoms (dark denim or neutral chinos) to multiply outfit combinations.'
            })

        if not has_shoes:
            gaps.append({
                'category': 'Footwear',
                'message': 'No shoes logged in your digital wardrobe.',
                'severity': 'medium',
                'recommendation': 'Add daily white sneakers or versatile loafers to ground your outfits.'
            })

        if not has_jackets and total_items >= 5:
            gaps.append({
                'category': 'Outerwear',
                'message': 'No layering pieces or jackets detected.',
                'severity': 'low',
                'recommendation': 'A classic denim jacket, blazer, or cardigan provides layering flexibility.'
            })

        # 2. Repeated Categories
        for cat, cnt in cat_counts.items():
            if cnt >= 5 and cnt / total_items > 0.40:
                repeated_categories.append(f"{cat.title()} accounts for {round(cnt/total_items*100)}% of your wardrobe ({cnt} items).")

        # 3. Color Concentration Check
        for color, cnt in color_counts.items():
            pct = round(cnt / total_items * 100)
            if pct >= 35:
                repeated_colors.append(f"{color.title()} represents {pct}% of your wardrobe ({cnt} items). Consider warm earth tones or complementary accents to diversify.")

        # 4. Item Pairing & Versatility Analysis (Replacing artificial wear count frequency)
        item_pairings = []
        total_valid_pairs = 0
        
        for it in items:
            matching_items = [other for other in items if check_pairing(it, other)]
            m_count = len(matching_items)
            total_valid_pairs += m_count

            # Extract human-readable sample match names
            sample_names = [
                m.subcategory or f"{m.dominant_color} {m.category}"
                for m in matching_items[:3]
            ]

            if m_count >= 3:
                status = "high_versatility"
                advice = f"Core capsule staple. Matches effortlessly with {m_count} pieces in your closet."
            elif m_count in (1, 2):
                status = "moderate"
                advice = f"Moderate versatility. Pairs with {', '.join(sample_names)}."
            else:
                status = "isolated"
                advice = f"Low pairing potential (0-1 matches). Needs compatible neutral {('bottoms' if it.category in COMPLEMENTARY_PAIRS.get('jeans', set()) else 'tops/shoes')} to unlock styling."

            item_pairings.append({
                'item': it,
                'match_count': m_count,
                'pairing_status': status,
                'sample_matches': sample_names,
                'pairing_advice': advice
            })

        # Sort items by match count
        low_match_limit = 2 if total_items >= 8 else 1
        sorted_by_matches = sorted(item_pairings, key=lambda x: x['match_count'], reverse=True)
        versatile_items = [p for p in sorted_by_matches if p['match_count'] > low_match_limit]
        isolated_items = [p for p in sorted_by_matches if p['match_count'] <= low_match_limit]

        # Calculate approximate total 3-piece outfits
        # Estimate: tops * bottoms * shoes with compatible connections
        avg_matches = round(total_valid_pairs / (2 * max(1, total_items)), 1)
        tops = [it for it in items if it.category.lower() in {'tops', 'shirts', 't-shirts', 'blouses'}]
        bottoms = [it for it in items if it.category.lower() in {'bottoms', 'jeans', 'trousers', 'skirts'}]
        shoes = [it for it in items if it.category.lower() == 'shoes']

        combinations = 0
        for t in tops:
            for b in bottoms:
                if check_pairing(t, b):
                    if shoes:
                        for s in shoes:
                            if check_pairing(b, s) or check_pairing(t, s):
                                combinations += 1
                    else:
                        combinations += 1

        dresses = [it for it in items if it.category.lower() in {'dresses', 'traditional wear'}]
        for d in dresses:
            if shoes:
                for s in shoes:
                    if check_pairing(d, s):
                        combinations += 1
            else:
                combinations += 1

        # Add gap alert if user has isolated pieces
        if len(isolated_items) > 0 and total_items >= 3:
            gaps.append({
                'category': 'Low-Match Pieces',
                'message': f"{len(isolated_items)} piece{'s' if len(isolated_items) > 1 else ''} in your closet {'have' if len(isolated_items) > 1 else 'has'} 1 or 0 matching combinations.",
                'severity': 'medium',
                'recommendation': 'Focus on versatile neutral basics to unlock combinations for your isolated clothes.'
            })

        # Backward compatibility for legacy tests/clients: underused_items = isolated items
        underused = [p['item'] for p in isolated_items]

        return {
            'total_items': total_items,
            'category_counts': cat_counts,
            'color_counts': color_counts,
            'gaps': gaps,
            'repeated_categories': repeated_categories,
            'repeated_colors': repeated_colors,
            'underused_items': underused,
            'isolated_items': isolated_items,
            'versatile_items': versatile_items,
            'total_outfit_combinations': combinations,
            'average_matches_per_item': avg_matches
        }

gap_analyzer = WardrobeGapAnalyzer()
