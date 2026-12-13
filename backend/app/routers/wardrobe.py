import json
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional

from ..database import get_db
from ..models.user import User
from ..models.wardrobe import WardrobeItem
from ..schemas.wardrobe import WardrobeItemCreate, WardrobeItemUpdate, WardrobeItemResponse
from ..utils.auth_utils import get_current_user
from ..utils.storage import save_uploaded_image
from ..services.ml_client import ml_client
from ..services.vector_store import vector_store

from ..services.gap_analyzer import gap_analyzer

router = APIRouter(prefix="/api/wardrobe", tags=["Wardrobe Management"])

def format_item_response(it: WardrobeItem, match_count: int = 0) -> WardrobeItemResponse:
    cpw = round(it.purchase_price / max(1, it.wear_count), 2) if it.purchase_price > 0 else 0.0
    return WardrobeItemResponse(
        id=it.id,
        user_id=it.user_id,
        category=it.category,
        subcategory=it.subcategory or '',
        dominant_color=it.dominant_color,
        dominant_hex=it.dominant_hex or '#000000',
        secondary_colors=it.secondary_colors or '[]',
        pattern=it.pattern or 'solid',
        material=it.material or 'cotton',
        style=it.style or 'casual',
        occasion=it.occasion or 'casual outing',
        season=it.season or 'all-season',
        brand=it.brand or '',
        purchase_price=it.purchase_price,
        purchase_date=it.purchase_date or '',
        wear_count=it.wear_count,
        favorite=it.favorite,
        image_path=it.image_path,
        cost_per_wear=cpw,
        match_count=getattr(it, 'match_count', match_count),
        created_at=it.created_at,
        updated_at=it.updated_at
    )

@router.get("", response_model=List[WardrobeItemResponse])
def get_wardrobe(
    category: Optional[str] = None,
    color: Optional[str] = None,
    season: Optional[str] = None,
    style: Optional[str] = None,
    favorite: Optional[bool] = None,
    search: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id)
    if category:
        query = query.filter(WardrobeItem.category.ilike(f"%{category}%"))
    if color:
        query = query.filter(WardrobeItem.dominant_color.ilike(f"%{color}%"))
    if season and season != 'all-season':
        query = query.filter((WardrobeItem.season == season) | (WardrobeItem.season == 'all-season'))
    if style:
        query = query.filter(WardrobeItem.style.ilike(f"%{style}%"))
    if favorite is not None:
        query = query.filter(WardrobeItem.favorite == favorite)
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            (WardrobeItem.category.ilike(search_pattern)) |
            (WardrobeItem.subcategory.ilike(search_pattern)) |
            (WardrobeItem.dominant_color.ilike(search_pattern)) |
            (WardrobeItem.brand.ilike(search_pattern)) |
            (WardrobeItem.style.ilike(search_pattern))
        )
    all_user_items = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id).all()
    match_map = gap_analyzer.compute_item_matches(all_user_items)
    items = query.order_by(WardrobeItem.id.desc()).all()
    return [format_item_response(it, match_count=match_map.get(it.id, 0)) for it in items]

@router.post("/analyze")
async def analyze_clothing_image(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user)
):
    """
    Extracts category, dominant/secondary colors, and visual embedding from image without saving to DB yet.
    """
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="No image provided.")
    analysis = await ml_client.analyze_image(content, filename=file.filename or "upload.jpg")
    return analysis

@router.post("/upload", response_model=WardrobeItemResponse)
async def upload_clothing(
    file: UploadFile = File(...),
    category: Optional[str] = Form(None),
    subcategory: Optional[str] = Form(None),
    dominant_color: Optional[str] = Form(None),
    style: Optional[str] = Form(None),
    occasion: Optional[str] = Form(None),
    season: Optional[str] = Form(None),
    material: Optional[str] = Form(None),
    pattern: Optional[str] = Form(None),
    brand: Optional[str] = Form(""),
    purchase_price: Optional[float] = Form(0.0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Uploads clothing image, executes computer-vision analysis, and creates wardrobe item.
    """
    # 1. Save file locally
    image_rel_path = save_uploaded_image(file, user_id=user.id)
    
    # 2. Re-read content for ML analysis
    file.file.seek(0)
    content = file.file.read()
    analysis = await ml_client.analyze_image(content, filename=file.filename or "upload.jpg")

    item = WardrobeItem(
        user_id=user.id,
        category=category or analysis.get('category', 'Tops'),
        subcategory=subcategory or analysis.get('subcategory', 'Item'),
        dominant_color=dominant_color or analysis.get('dominant_color', 'black'),
        dominant_hex=analysis.get('dominant_hex', '#000000'),
        secondary_colors=json.dumps(analysis.get('secondary_colors', [])),
        pattern=pattern or analysis.get('pattern', 'solid'),
        material=material or 'cotton',
        style=style or analysis.get('style', 'casual'),
        occasion=occasion or analysis.get('occasion', 'casual outing'),
        season=season or analysis.get('season', 'all-season'),
        brand=brand or '',
        purchase_price=purchase_price or 0.0,
        wear_count=0,
        favorite=False,
        image_path=image_rel_path,
        embedding=json.dumps(analysis.get('embedding', []))
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return format_item_response(item)

@router.post("", response_model=WardrobeItemResponse)
def create_wardrobe_item(
    item_in: WardrobeItemCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = WardrobeItem(
        user_id=user.id,
        category=item_in.category,
        subcategory=item_in.subcategory or '',
        dominant_color=item_in.dominant_color,
        dominant_hex=item_in.dominant_hex or '#000000',
        secondary_colors=item_in.secondary_colors or '[]',
        pattern=item_in.pattern or 'solid',
        material=item_in.material or 'cotton',
        style=item_in.style or 'casual',
        occasion=item_in.occasion or 'casual outing',
        season=item_in.season or 'all-season',
        brand=item_in.brand or '',
        purchase_price=item_in.purchase_price or 0.0,
        purchase_date=item_in.purchase_date or '',
        wear_count=item_in.wear_count or 0,
        favorite=False,
        image_path=item_in.image_path,
        embedding=item_in.embedding
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return format_item_response(item)

@router.get("/{item_id}", response_model=WardrobeItemResponse)
def get_wardrobe_item(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(WardrobeItem).filter(WardrobeItem.id == item_id, WardrobeItem.user_id == user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Wardrobe item not found.")
    return format_item_response(item)

@router.put("/{item_id}", response_model=WardrobeItemResponse)
def update_wardrobe_item(
    item_id: int,
    item_in: WardrobeItemUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(WardrobeItem).filter(WardrobeItem.id == item_id, WardrobeItem.user_id == user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Wardrobe item not found.")

    for field, val in item_in.model_dump(exclude_unset=True).items():
        setattr(item, field, val)

    db.commit()
    db.refresh(item)
    return format_item_response(item)

@router.delete("/{item_id}")
def delete_wardrobe_item(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(WardrobeItem).filter(WardrobeItem.id == item_id, WardrobeItem.user_id == user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Wardrobe item not found.")
    db.delete(item)
    db.commit()
    return {"status": "ok", "message": "Item deleted."}

@router.post("/{item_id}/favorite", response_model=WardrobeItemResponse)
def toggle_favorite(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(WardrobeItem).filter(WardrobeItem.id == item_id, WardrobeItem.user_id == user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Wardrobe item not found.")
    item.favorite = not item.favorite
    db.commit()
    db.refresh(item)
    return format_item_response(item)

@router.post("/{item_id}/wear", response_model=WardrobeItemResponse)
def increment_wear(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(WardrobeItem).filter(WardrobeItem.id == item_id, WardrobeItem.user_id == user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Wardrobe item not found.")
    item.wear_count += 1
    db.commit()
    db.refresh(item)
    return format_item_response(item)
