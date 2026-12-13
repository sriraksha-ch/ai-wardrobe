from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional

from ..database import get_db
from ..models.user import User
from ..models.wardrobe import WardrobeItem
from ..schemas.outfit import OutfitGenerateRequest, OutfitResponse, CompatibilityEvaluateRequest, CIRRequest
from ..schemas.wardrobe import WardrobeItemResponse
from ..utils.auth_utils import get_current_user
from ..services.recommendation_engine import recommendation_engine, item_to_dict
from ..services.vector_store import vector_store
from ..services.ml_client import ml_client
from .wardrobe import format_item_response

router = APIRouter(prefix="/api/recommendations", tags=["Outfit Recommendations & Compatibility"])

@router.post("/outfit", response_model=List[OutfitResponse])
async def generate_outfit(
    req: OutfitGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    items = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id).all()
    if not items:
        raise HTTPException(
            status_code=400,
            detail="Your wardrobe is currently empty. Please upload a few clothing items first."
        )

    outfits = await recommendation_engine.generate_outfits(
        wardrobe_items=items,
        occasion=req.occasion or "casual outing",
        season=req.season or "all-season",
        style=req.style or "casual",
        description=req.description or "",
        anchor_item_id=req.anchor_item_id,
        max_results=2
    )

    responses = []
    for o in outfits:
        responses.append(OutfitResponse(
            name=o['name'],
            occasion=o['occasion'],
            season=o['season'],
            style=o['style'],
            compatibility_score=o['compatibility_score'],
            attention_score=o['attention_score'],
            color_score=o.get('color_score'),
            structure_score=o.get('structure_score'),
            items=[format_item_response(it) for it in o['items']],
            explanation=o['explanation'],
            is_favorite=False
        ))
    return responses

@router.get("/complementary/{item_id}", response_model=List[Dict[str, Any]])
async def get_complementary_pieces(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    target = db.query(WardrobeItem).filter(WardrobeItem.id == item_id, WardrobeItem.user_id == user.id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target wardrobe item not found.")

    all_items = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id).all()
    comp_list = await recommendation_engine.get_complementary_items(target, all_items, limit=6)

    formatted = []
    for c in comp_list:
        formatted.append({
            'item': format_item_response(c['item']),
            'compatibility_score': c['compatibility_score'],
            'reasons': c['reasons']
        })
    return formatted

@router.get("/similar/{item_id}", response_model=List[Dict[str, Any]])
async def get_similar_pieces(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    target = db.query(WardrobeItem).filter(WardrobeItem.id == item_id, WardrobeItem.user_id == user.id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target wardrobe item not found.")

    if not target.embedding:
        return []

    import json
    try: target_emb = json.loads(target.embedding)
    except: return []

    all_items = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id, WardrobeItem.id != item_id).all()
    item_dicts = [{'id': it.id, 'category': it.category, 'dominant_color': it.dominant_color, 'embedding': it.embedding} for it in all_items]
    
    matches = vector_store.search_similar(target_emb, item_dicts, top_k=5, threshold=0.88)
    
    id_map = {it.id: it for it in all_items}
    formatted = []
    for m in matches:
        item_id_matched = m['item']['id']
        if item_id_matched in id_map:
            formatted.append({
                'item': format_item_response(id_map[item_id_matched]),
                'similarity_score': m['similarity'],
                'similarity_pct': m['similarity_pct'],
                'is_duplicate': m['is_duplicate']
            })
    return formatted

@router.post("/compatibility")
async def evaluate_custom_outfit(
    req: CompatibilityEvaluateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    items = db.query(WardrobeItem).filter(
        WardrobeItem.id.in_(req.item_ids),
        WardrobeItem.user_id == user.id
    ).all()
    if not items:
        raise HTTPException(status_code=400, detail="No matching wardrobe items found.")

    item_dicts = [item_to_dict(it) for it in items]
    score_data = await ml_client.score_compatibility(
        items=item_dicts,
        target_occasion=req.occasion or "casual outing",
        target_style=req.style or "casual"
    )
    return score_data

@router.post("/cir")
async def retrieve_cir_items(
    req: CIRRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves complementary items tailored to selected items from a generated outfit,
    conditioned on the user's taste description, occasion, and target category.
    """
    all_items = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id).all()
    if not all_items:
        raise HTTPException(status_code=400, detail="Your wardrobe is currently empty.")

    id_map = {it.id: it for it in all_items}
    partial_models = [id_map[i] for i in req.partial_item_ids if i in id_map]
    if not partial_models:
        raise HTTPException(
            status_code=400,
            detail="Please select at least one item from a generated outfit to find complementary pieces."
        )

    partial_dicts = [item_to_dict(it) for it in partial_models]
    candidate_dicts = [item_to_dict(it) for it in all_items if it.id not in req.partial_item_ids]

    combined_desc = " ".join(
        p for p in [req.target_description, req.occasion, req.style] if p
    ).strip()

    matches = await ml_client.retrieve_cir(
        partial_outfit=partial_dicts,
        candidates=candidate_dicts,
        target_description=combined_desc,
        target_category=req.target_category or "",
        top_k=req.top_k
    )

    desc_tokens = [w.strip().lower() for w in (req.target_description or "").replace(",", " ").split() if len(w.strip()) >= 3]
    formatted = []
    for m in matches:
        raw_item = m.get('item', {})
        cid = raw_item.get('id')
        if cid in id_map:
            model_item = id_map[cid]
            score = float(m.get('compatibility_score', 0.0))
            reasons = list(m.get('reasons', []))
            if req.occasion and model_item.occasion.lower() == req.occasion.lower():
                score = min(98.5, round(score + 4.0, 1))
                reasons.insert(0, f"Matches your selected occasion ({req.occasion}).")
            if desc_tokens:
                haystack = f"{model_item.category} {model_item.subcategory} {model_item.dominant_color} {model_item.style}".lower()
                if any(tok in haystack for tok in desc_tokens):
                    score = min(98.5, round(score + 5.0, 1))
                    reasons.insert(0, f"Aligned with your description (\"{req.target_description}\").")

            formatted.append({
                'item': format_item_response(model_item),
                'cir_similarity_pct': m.get('cir_similarity_pct', 0.0),
                'compatibility_score': score,
                'reasons': reasons
            })
    formatted.sort(key=lambda x: x['compatibility_score'], reverse=True)
    return formatted
