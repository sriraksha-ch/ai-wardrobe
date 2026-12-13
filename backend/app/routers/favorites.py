import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from pydantic import BaseModel

from ..database import get_db
from ..models.user import User
from ..models.wardrobe import WardrobeItem
from ..models.outfit import Outfit, OutfitItem, FavoriteOutfit
from ..schemas.wardrobe import WardrobeItemResponse
from ..schemas.outfit import OutfitResponse
from ..utils.auth_utils import get_current_user
from .wardrobe import format_item_response

router = APIRouter(prefix="/api/favorites", tags=["Favorites"])

class SaveOutfitRequest(BaseModel):
    name: str = "My Favorite Outfit"
    occasion: str = "casual outing"
    season: str = "all-season"
    style: str = "casual"
    compatibility_score: float = 85.0
    attention_score: float = 80.0
    item_ids: List[int]
    explanation: List[str] = []

@router.post("/outfit")
def save_favorite_outfit(
    req: SaveOutfitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    outfit = Outfit(
        user_id=user.id,
        name=req.name,
        occasion=req.occasion,
        season=req.season,
        style=req.style,
        compatibility_score=req.compatibility_score,
        attention_score=req.attention_score,
        explanation=json.dumps(req.explanation)
    )
    db.add(outfit)
    db.commit()
    db.refresh(outfit)

    for item_id in req.item_ids:
        oi = OutfitItem(outfit_id=outfit.id, wardrobe_item_id=item_id)
        db.add(oi)

    fav = FavoriteOutfit(user_id=user.id, outfit_id=outfit.id)
    db.add(fav)
    db.commit()

    return {"status": "ok", "outfit_id": outfit.id, "message": "Outfit saved to favorites."}

@router.delete("/outfit/{outfit_id}")
def remove_favorite_outfit(
    outfit_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    fav = db.query(FavoriteOutfit).filter(
        FavoriteOutfit.outfit_id == outfit_id,
        FavoriteOutfit.user_id == user.id
    ).first()
    if not fav:
        raise HTTPException(status_code=404, detail="Favorite outfit not found.")
    
    outfit = db.query(Outfit).filter(Outfit.id == outfit_id, Outfit.user_id == user.id).first()
    if outfit:
        db.delete(outfit)
    db.delete(fav)
    db.commit()
    return {"status": "ok", "message": "Outfit removed from favorites."}

@router.get("/outfits", response_model=List[OutfitResponse])
def get_favorite_outfits(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    favs = db.query(FavoriteOutfit).filter(FavoriteOutfit.user_id == user.id).all()
    results = []
    for f in favs:
        outfit = f.outfit
        if not outfit:
            continue
        try:
            explanations = json.loads(outfit.explanation)
        except Exception:
            explanations = []
            
        items = [oi.wardrobe_item for oi in outfit.items if oi.wardrobe_item]
        results.append(OutfitResponse(
            id=outfit.id,
            name=outfit.name,
            occasion=outfit.occasion,
            season=outfit.season,
            style=outfit.style,
            compatibility_score=outfit.compatibility_score,
            attention_score=outfit.attention_score,
            items=[format_item_response(it) for it in items],
            explanation=explanations,
            is_favorite=True,
            created_at=outfit.created_at
        ))
    return results

@router.get("/clothes", response_model=List[WardrobeItemResponse])
def get_favorite_clothes(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    items = db.query(WardrobeItem).filter(
        WardrobeItem.user_id == user.id,
        WardrobeItem.favorite == True
    ).order_by(WardrobeItem.id.desc()).all()
    return [format_item_response(it) for it in items]
