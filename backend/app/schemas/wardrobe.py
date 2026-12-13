from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

class WardrobeItemCreate(BaseModel):
    category: str
    subcategory: Optional[str] = ''
    dominant_color: str
    dominant_hex: Optional[str] = '#000000'
    secondary_colors: Optional[str] = '[]'
    pattern: Optional[str] = 'solid'
    material: Optional[str] = 'cotton'
    style: Optional[str] = 'casual'
    occasion: Optional[str] = 'casual outing'
    season: Optional[str] = 'all-season'
    brand: Optional[str] = ''
    purchase_price: Optional[float] = 0.0
    purchase_date: Optional[str] = ''
    wear_count: Optional[int] = 0
    image_path: Optional[str] = None
    embedding: Optional[str] = None

class WardrobeItemUpdate(BaseModel):
    category: Optional[str] = None
    subcategory: Optional[str] = None
    dominant_color: Optional[str] = None
    dominant_hex: Optional[str] = None
    secondary_colors: Optional[str] = None
    pattern: Optional[str] = None
    material: Optional[str] = None
    style: Optional[str] = None
    occasion: Optional[str] = None
    season: Optional[str] = None
    brand: Optional[str] = None
    purchase_price: Optional[float] = None
    purchase_date: Optional[str] = None
    wear_count: Optional[int] = None
    favorite: Optional[bool] = None

class WardrobeItemResponse(BaseModel):
    id: int
    user_id: int
    category: str
    subcategory: str
    dominant_color: str
    dominant_hex: str
    secondary_colors: str
    pattern: str
    material: str
    style: str
    occasion: str
    season: str
    brand: str
    purchase_price: float
    purchase_date: str
    wear_count: int
    favorite: bool
    image_path: Optional[str] = None
    cost_per_wear: float = 0.0
    match_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
