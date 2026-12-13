from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from urllib.parse import urlparse, urljoin
from io import BytesIO
import ipaddress
import socket
import re
import html as html_lib
import httpx
from PIL import Image

from ..database import get_db
from ..models.user import User
from ..models.wardrobe import WardrobeItem
from ..models.shopping import PurchaseCandidate
from ..schemas.shopping import (
    AnalyzeUrlRequest,
    ShouldIBuyRequest,
    ShouldIBuyResponse,
    CostPerWearRequest,
    CostPerWearResponse,
    CostPerWearMilestone,
)
from ..utils.auth_utils import get_current_user
from ..utils.storage import save_uploaded_image, save_image_bytes, MAX_FILE_SIZE
from ..services.decision_engine import decision_engine, parse_focus_item
from ..services.ml_client import ml_client
from .wardrobe import format_item_response

router = APIRouter(prefix="/api/shopping", tags=["Smart Shopping & Decision Support"])


def _validate_public_http_url(raw_url: str) -> str:
    parsed = urlparse((raw_url or "").strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=400, detail="Please enter a valid http:// or https:// image or product link.")
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1") or host.endswith(".local"):
        raise HTTPException(status_code=400, detail="Private or local URLs are not allowed.")
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip_obj = ipaddress.ip_address(info[4][0])
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
                raise HTTPException(status_code=400, detail="Private network URLs cannot be fetched.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Could not resolve hostname in URL.")
    return parsed.geturl()


def _extract_meta_from_html(page_html: str, base_url: str) -> tuple[Optional[str], Optional[float]]:
    img_patterns = [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image["\']',
    ]
    found_img = None
    for pat in img_patterns:
        m = re.search(pat, page_html, flags=re.IGNORECASE)
        if m and m.group(1).strip():
            found_img = urljoin(base_url, html_lib.unescape(m.group(1).strip()))
            break

    detected_price = None
    price_patterns = [
        r'<meta[^>]+(?:property|name)=["\'](?:product:price:amount|og:price:amount)["\'][^>]+content=["\']([0-9.,]+)["\']',
        r'"price"\s*:\s*"?([0-9]+(?:\.[0-9]+)?)"?',
    ]
    for ppat in price_patterns:
        pm = re.search(ppat, page_html, flags=re.IGNORECASE)
        if pm:
            try:
                detected_price = float(pm.group(1).replace(",", ""))
                break
            except ValueError:
                pass
    return found_img, detected_price


def _infer_image_ext(content_type: str, url: str) -> str:
    ct = (content_type or "").lower()
    if "png" in ct:
        return ".png"
    if "webp" in ct:
        return ".webp"
    path = urlparse(url).path.lower()
    if path.endswith(".png"):
        return ".png"
    if path.endswith(".webp"):
        return ".webp"
    return ".jpg"


def _apply_focus_hint(analysis: Dict[str, Any], focus_item: Optional[str]) -> Dict[str, Any]:
    parsed = parse_focus_item(focus_item or "")
    if parsed.get("category"):
        analysis["category"] = parsed["category"]
    if parsed.get("subcategory"):
        analysis["subcategory"] = parsed["subcategory"]
    if parsed.get("dominant_color"):
        analysis["dominant_color"] = parsed["dominant_color"]
    if parsed.get("style"):
        analysis["style"] = parsed["style"]
    return analysis


@router.post("/analyze")
async def analyze_candidate_image(
    file: UploadFile = File(...),
    focus_item: Optional[str] = Form(""),
    user: User = Depends(get_current_user)
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="No candidate image uploaded.")
    rel_path = save_uploaded_image(file, user_id=user.id)
    analysis = await ml_client.analyze_image(content, filename=file.filename or "candidate.jpg")
    analysis['image_path'] = rel_path
    return _apply_focus_hint(analysis, focus_item)


@router.post("/analyze-url")
async def analyze_candidate_url(
    req: AnalyzeUrlRequest,
    user: User = Depends(get_current_user)
):
    target_url = _validate_public_http_url(req.url)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "image/*,text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
    }
    detected_price: Optional[float] = None
    image_url = target_url

    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers=headers) as client:
            resp = await client.get(target_url)
            if resp.status_code >= 400:
                raise HTTPException(
                    status_code=400,
                    detail="Could not access that link directly. Try pasting the direct image URL or uploading a screenshot."
                )

            ctype = (resp.headers.get("content-type") or "").lower()
            if ctype.startswith("image/"):
                img_bytes = resp.content
            else:
                extracted_img, detected_price = _extract_meta_from_html(resp.text, str(resp.url))
                if not extracted_img:
                    raise HTTPException(
                        status_code=400,
                        detail="No garment image found on that link. Try copying the direct image URL or uploading a screenshot."
                    )
                image_url = _validate_public_http_url(extracted_img)
                img_resp = await client.get(image_url)
                if img_resp.status_code >= 400:
                    raise HTTPException(status_code=400, detail="Could not download garment image from the linked page.")
                ctype = (img_resp.headers.get("content-type") or "").lower()
                img_bytes = img_resp.content
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Failed to fetch that URL. Check the link or upload/capture an image directly."
        )

    if not img_bytes or len(img_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="Fetched image is empty or exceeds the 10 MB limit.")

    try:
        with Image.open(BytesIO(img_bytes)) as im:
            im.verify()
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="The linked file is not a valid image."
        )

    ext = _infer_image_ext(ctype, image_url)
    rel_path = save_image_bytes(img_bytes, user_id=user.id, ext=ext)
    analysis = await ml_client.analyze_image(img_bytes, filename=f"url_candidate{ext}")
    analysis['image_path'] = rel_path
    if detected_price is not None and detected_price > 0:
        analysis['detected_price'] = round(detected_price, 2)
    return _apply_focus_hint(analysis, req.focus_item)


@router.post("/should-i-buy", response_model=ShouldIBuyResponse)
def evaluate_should_i_buy(
    req: ShouldIBuyRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    wardrobe = db.query(WardrobeItem).filter(WardrobeItem.user_id == user.id).all()
    result = decision_engine.evaluate_purchase(req.model_dump(), wardrobe)

    # Record evaluation history in DB
    candidate = PurchaseCandidate(
        user_id=user.id,
        image_path=req.image_path,
        category=req.category,
        dominant_color=req.dominant_color,
        price=float(req.price or 0.0),
        expected_wears=req.expected_wears,
        decision=result['decision'],
        reason=result['reason'],
        cost_per_wear=result['cost_per_wear'],
        new_outfit_estimate=result['new_outfit_estimate'],
        similar_count=result['similar_count']
    )
    db.add(candidate)
    db.commit()

    return ShouldIBuyResponse(
        decision=result['decision'],
        reason=result['reason'],
        cost_per_wear=result['cost_per_wear'],
        new_outfit_estimate=result['new_outfit_estimate'],
        similar_count=result['similar_count'],
        similar_items=[],
        is_standalone_piece=result.get('is_standalone_piece', False),
        paired_items=[format_item_response(it) for it in result.get('paired_items', [])],
        layering_items=[format_item_response(it) for it in result.get('layering_items', [])],
        gap_filling_score=result['gap_filling_score'],
        similarity_penalty=result['similarity_penalty'],
        factor_breakdown=result['factor_breakdown']
    )

@router.get("/cost-per-wear", response_model=CostPerWearResponse)
def calculate_cost_per_wear_get(price: float, wears: int = 20):
    return calculate_cost_per_wear(CostPerWearRequest(price=price, wears=wears))

@router.post("/cost-per-wear", response_model=CostPerWearResponse)
def calculate_cost_per_wear(req: CostPerWearRequest):
    price = float(req.price)
    wears = max(1, int(req.wears))
    cpw = round(price / wears, 2)
    
    milestones_wears = [5, 10, 20, 35, 50, 75, 100]
    milestones = [
        CostPerWearMilestone(wears=w, cost_per_wear=round(price / w, 2))
        for w in milestones_wears
    ]
    
    if cpw <= 50.0:
        verdict = "Exceptional utility (Under ₹50/wear)."
    elif cpw <= 120.0:
        verdict = "Healthy investment (₹50 - ₹120/wear)."
    elif cpw <= 250.0:
        verdict = "Moderate investment (₹120 - ₹250/wear). Aim to wear more often."
    else:
        verdict = "High cost per wear (> ₹250/wear). High risk of sitting unused."

    return CostPerWearResponse(
        price=price,
        wears=wears,
        cost_per_wear=cpw,
        verdict=verdict,
        milestones=milestones
    )
