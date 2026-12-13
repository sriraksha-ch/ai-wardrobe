from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from .wardrobe import WardrobeItemResponse

class AnalyzeUrlRequest(BaseModel):
    url: str
    focus_item: Optional[str] = ""


class ShouldIBuyRequest(BaseModel):
    category: str
    subcategory: Optional[str] = ""
    dominant_color: str
    focus_item: Optional[str] = ""
    price: Optional[float] = 0.0
    expected_wears: int = 20
    style: Optional[str] = "casual"
    occasion: Optional[str] = "casual outing"
    image_path: Optional[str] = None
    embedding: Optional[List[float]] = None

class ShouldIBuyResponse(BaseModel):
    decision: str  # BUY, MAYBE, SKIP
    reason: str
    cost_per_wear: float
    new_outfit_estimate: int
    similar_count: int
    similar_items: List[WardrobeItemResponse]
    is_standalone_piece: bool = False
    paired_items: List[WardrobeItemResponse] = []
    layering_items: List[WardrobeItemResponse] = []
    gap_filling_score: float
    similarity_penalty: float
    factor_breakdown: Dict[str, Any]

class CostPerWearRequest(BaseModel):
    price: float
    wears: int = 20

class CostPerWearMilestone(BaseModel):
    wears: int
    cost_per_wear: float

class CostPerWearResponse(BaseModel):
    price: float
    wears: int
    cost_per_wear: float
    verdict: str
    milestones: List[CostPerWearMilestone]
