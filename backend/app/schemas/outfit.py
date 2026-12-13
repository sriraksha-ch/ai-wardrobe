from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from .wardrobe import WardrobeItemResponse

class OutfitGenerateRequest(BaseModel):
    occasion: Optional[str] = "casual outing"
    season: Optional[str] = "all-season"
    style: Optional[str] = "casual"
    description: Optional[str] = ""
    anchor_item_id: Optional[int] = None

class OutfitItemDetail(BaseModel):
    id: int
    category: str
    subcategory: str
    dominant_color: str
    dominant_hex: str
    image_path: Optional[str] = None
    style: str
    wear_count: int

class OutfitResponse(BaseModel):
    id: Optional[int] = None
    name: str = "Curated Outfit"
    occasion: str
    season: str
    style: str
    compatibility_score: float
    attention_score: float
    color_score: Optional[float] = None
    structure_score: Optional[float] = None
    items: List[WardrobeItemResponse]
    explanation: List[str]
    is_favorite: bool = False
    created_at: Optional[datetime] = None

class CompatibilityEvaluateRequest(BaseModel):
    item_ids: List[int]
    occasion: Optional[str] = "casual outing"
    style: Optional[str] = "casual"

class CIRRequest(BaseModel):
    partial_item_ids: List[int] = []
    target_category: Optional[str] = ""
    target_description: Optional[str] = ""
    occasion: Optional[str] = ""
    style: Optional[str] = ""
    top_k: int = 6

