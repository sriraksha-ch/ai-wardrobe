from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from ..database import get_db
from ..models.user import User
from ..models.wardrobe import WardrobeItem
from ..schemas.intelligence import (
    GapAnalysisResponse,
    DuplicatesResponse,
    WardrobeStatsResponse,
    DuplicatePair,
    WardrobeGapAlert,
    ItemPairingProfile
)
from ..utils.auth_utils import get_current_user
from ..services.gap_analyzer import gap_analyzer
from ..services.vector_store import vector_store
from .wardrobe import format_item_response

router = APIRouter(prefix="/api/intelligence", tags=["Wardrobe Intelligence & Analytics"])

@router.get("/gaps", response_model=GapAnalysisResponse)
def get_wardrobe_gaps(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id).all()
    analysis = gap_analyzer.analyze_wardrobe(items)
    
    isolated_profiles = [
        ItemPairingProfile(
            item=format_item_response(p['item'], match_count=p['match_count']),
            match_count=p['match_count'],
            pairing_status=p['pairing_status'],
            sample_matches=p['sample_matches'],
            pairing_advice=p['pairing_advice']
        )
        for p in analysis.get('isolated_items', [])
    ]

    versatile_profiles = [
        ItemPairingProfile(
            item=format_item_response(p['item'], match_count=p['match_count']),
            match_count=p['match_count'],
            pairing_status=p['pairing_status'],
            sample_matches=p['sample_matches'],
            pairing_advice=p['pairing_advice']
        )
        for p in analysis.get('versatile_items', [])
    ]

    return GapAnalysisResponse(
        total_items=analysis['total_items'],
        category_counts=analysis['category_counts'],
        color_counts=analysis['color_counts'],
        gaps=[WardrobeGapAlert(**g) for g in analysis['gaps']],
        repeated_categories=analysis['repeated_categories'],
        repeated_colors=analysis['repeated_colors'],
        underused_items=[format_item_response(it) for it in analysis['underused_items']],
        isolated_items=isolated_profiles,
        versatile_items=versatile_profiles,
        total_outfit_combinations=analysis.get('total_outfit_combinations', 0),
        average_matches_per_item=analysis.get('average_matches_per_item', 0.0)
    )

@router.get("/duplicates", response_model=DuplicatesResponse)
def get_wardrobe_duplicates(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id).all()
    id_map = {it.id: it for it in items}
    
    raw_item_dicts = [
        {'id': it.id, 'category': it.category, 'subcategory': it.subcategory, 'dominant_color': it.dominant_color, 'embedding': it.embedding}
        for it in items
    ]
    raw_duplicates = vector_store.find_all_duplicates(raw_item_dicts, threshold=0.86)
    
    pairs = []
    for dup in raw_duplicates:
        id1 = dup['item1']['id']
        id2 = dup['item2']['id']
        if id1 in id_map and id2 in id_map:
            pairs.append(DuplicatePair(
                item1=format_item_response(id_map[id1]),
                item2=format_item_response(id_map[id2]),
                similarity_score=dup['similarity_score'],
                similarity_pct=dup['similarity_pct'],
                message=dup['message']
            ))

    return DuplicatesResponse(
        total_duplicates=len(pairs),
        duplicate_pairs=pairs
    )

@router.get("/statistics", response_model=WardrobeStatsResponse)
def get_wardrobe_statistics(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id).all()
    total_items = len(items)
    
    if total_items == 0:
        return WardrobeStatsResponse(
            total_items=0,
            total_wardrobe_value=0.0,
            average_cost_per_wear=0.0,
            average_matches_per_item=0.0,
            total_outfit_combinations=0,
            most_common_category="None",
            most_common_color="None",
            most_worn_item=None,
            most_versatile_item=None,
            least_worn_items=[],
            isolated_items=[],
            favorite_count=0,
            category_distribution={},
            color_distribution={}
        )

    categories = [it.category for it in items]
    colors = [it.dominant_color for it in items]
    
    cat_dist = dict(Counter(categories))
    col_dist = dict(Counter(colors))
    
    most_cat = max(cat_dist, key=cat_dist.get) if cat_dist else "None"
    most_col = max(col_dist, key=col_dist.get) if col_dist else "None"
    
    total_val = sum(it.purchase_price for it in items if it.purchase_price)
    
    items_with_wears = [it for it in items if it.purchase_price > 0]
    avg_cpw = 0.0
    if items_with_wears:
        cpws = [it.purchase_price / max(1, it.wear_count) for it in items_with_wears]
        avg_cpw = round(sum(cpws) / len(cpws), 2)
        
    # Pairing matches computation
    match_map = gap_analyzer.compute_item_matches(items)
    sorted_by_matches = sorted(items, key=lambda x: match_map.get(x.id, 0), reverse=True)
    most_versatile = sorted_by_matches[0] if sorted_by_matches and match_map.get(sorted_by_matches[0].id, 0) > 0 else None
    low_match_limit = 2 if total_items >= 8 else 1
    isolated = [it for it in sorted_by_matches if match_map.get(it.id, 0) <= low_match_limit]
    
    total_valid_pairs = sum(match_map.values())
    avg_matches = round(total_valid_pairs / (2 * max(1, total_items)), 1)
    
    sorted_by_wear = sorted(items, key=lambda x: x.wear_count, reverse=True)
    most_worn = sorted_by_wear[0] if sorted_by_wear else None
    least_worn = sorted_by_wear[-4:] if len(sorted_by_wear) >= 4 else sorted_by_wear
    
    fav_count = sum(1 for it in items if it.favorite)

    return WardrobeStatsResponse(
        total_items=total_items,
        total_wardrobe_value=round(total_val, 2),
        average_cost_per_wear=avg_cpw,
        average_matches_per_item=avg_matches,
        total_outfit_combinations=int(avg_matches * len(categories) * 0.5),
        most_common_category=most_cat,
        most_common_color=most_col,
        most_worn_item=format_item_response(most_worn, match_count=match_map.get(most_worn.id, 0)) if most_worn else None,
        most_versatile_item=format_item_response(most_versatile, match_count=match_map.get(most_versatile.id, 0)) if most_versatile else None,
        least_worn_items=[format_item_response(it, match_count=match_map.get(it.id, 0)) for it in least_worn],
        isolated_items=[format_item_response(it, match_count=match_map.get(it.id, 0)) for it in isolated],
        favorite_count=fav_count,
        category_distribution=cat_dist,
        color_distribution=col_dist
    )
