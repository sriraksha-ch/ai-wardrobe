from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from .wardrobe import WardrobeItemResponse

class WardrobeGapAlert(BaseModel):
    category: str
    message: str
    severity: str  # high, medium, low
    recommendation: str

class DuplicatePair(BaseModel):
    item1: WardrobeItemResponse
    item2: WardrobeItemResponse
    similarity_score: float
    similarity_pct: float
    message: str

class ItemPairingProfile(BaseModel):
    item: WardrobeItemResponse
    match_count: int
    pairing_status: str  # high_versatility, moderate, isolated
    sample_matches: List[str]
    pairing_advice: str

class GapAnalysisResponse(BaseModel):
    total_items: int
    category_counts: Dict[str, int]
    color_counts: Dict[str, int]
    gaps: List[WardrobeGapAlert]
    repeated_categories: List[str]
    repeated_colors: List[str]
    underused_items: List[WardrobeItemResponse] = []
    isolated_items: List[ItemPairingProfile] = []
    versatile_items: List[ItemPairingProfile] = []
    total_outfit_combinations: int = 0
    average_matches_per_item: float = 0.0

class DuplicatesResponse(BaseModel):
    total_duplicates: int
    duplicate_pairs: List[DuplicatePair]

class WardrobeStatsResponse(BaseModel):
    total_items: int
    total_wardrobe_value: float
    average_cost_per_wear: float
    average_matches_per_item: float = 0.0
    total_outfit_combinations: int = 0
    most_common_category: str
    most_common_color: str
    most_worn_item: Optional[WardrobeItemResponse] = None
    most_versatile_item: Optional[WardrobeItemResponse] = None
    least_worn_items: List[WardrobeItemResponse] = []
    isolated_items: List[WardrobeItemResponse] = []
    favorite_count: int
    category_distribution: Dict[str, int]
    color_distribution: Dict[str, int]
