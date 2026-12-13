"""
Polyvore Outfits Dataset Downloader & Feature Extractor (Marqo/polyvore on Hugging Face).

Downloads real clothing images, categories, text descriptions, and outfit groupings
from the public Polyvore dataset (`Marqo/polyvore`), filters non-apparel items,
maps Polyvore taxonomy to canonical wardrobe categories, creates disjoint outfit
train/val/test splits, and caches ResNet-18 512-dim embeddings + 128-dim visual vectors.
"""

import json
import os
import random
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import httpx
import numpy as np
import torch
import torchvision.transforms as T
from PIL import Image
from torchvision.models import ResNet18_Weights, resnet18

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "polyvore"
IMAGES_DIR = DATA_DIR / "images"

CANONICAL_CATEGORY_MAP = {
    # Tops & Shirts
    "tops": "Tops",
    "tank tops": "Tops",
    "tunics": "Tops",
    "camisoles": "Tops",
    "bodysuits": "Tops",
    "blouses": "Blouses",
    "shirts": "Shirts",
    "men's shirts": "Shirts",
    "button-downs": "Shirts",
    "t-shirts": "T-Shirts",
    "tees": "T-Shirts",
    "polo shirts": "T-Shirts",
    "sweaters": "Sweaters",
    "sweatshirts": "Sweaters",
    "hoodies": "Sweaters",
    "cardigans": "Sweaters",
    "pullovers": "Sweaters",
    "knitwear": "Sweaters",
    # Outerwear
    "coats": "Jackets",
    "jackets": "Jackets",
    "blazers": "Jackets",
    "vests": "Jackets",
    "outerwear": "Jackets",
    "trench coats": "Jackets",
    # Bottoms
    "jeans": "Jeans",
    "skinny jeans": "Jeans",
    "boyfriend jeans": "Jeans",
    "bootcut jeans": "Jeans",
    "straight leg jeans": "Jeans",
    "flared jeans": "Jeans",
    "trousers": "Trousers",
    "pants": "Trousers",
    "leggings": "Trousers",
    "shorts": "Trousers",
    "chinos": "Trousers",
    "wide-leg pants": "Trousers",
    "skirts": "Skirts",
    "mini skirts": "Skirts",
    "midi skirts": "Skirts",
    "maxi skirts": "Skirts",
    # Dresses
    "day dresses": "Dresses",
    "dresses": "Dresses",
    "evening dresses": "Dresses",
    "cocktail dresses": "Dresses",
    "maxi dresses": "Dresses",
    "mini dresses": "Dresses",
    "rompers": "Dresses",
    "jumpsuits": "Dresses",
    # Shoes
    "shoes": "Shoes",
    "boots": "Shoes",
    "ankle booties": "Shoes",
    "pumps": "Shoes",
    "sandals": "Shoes",
    "sneakers": "Shoes",
    "flats": "Shoes",
    "heels": "Shoes",
    "loafers": "Shoes",
    "wedges": "Shoes",
    "slip-ons": "Shoes",
    # Bags
    "handbags": "Bags",
    "bags": "Bags",
    "clutches": "Bags",
    "backpacks": "Bags",
    "totes": "Bags",
    "shoulder bags": "Bags",
    "crossbody bags": "Bags",
    "satchels": "Bags",
    # Accessories
    "sunglasses": "Accessories",
    "necklaces": "Accessories",
    "bracelets & bangles": "Accessories",
    "earrings": "Accessories",
    "watches": "Accessories",
    "accessories": "Accessories",
    "hats": "Accessories",
    "scarves": "Accessories",
    "belts": "Accessories",
    "rings": "Accessories",
    "jewelry": "Accessories",
    "gloves": "Accessories",
}


def map_polyvore_category(raw_cat: str) -> Optional[str]:
    if not raw_cat:
        return None
    key = raw_cat.strip().lower()
    if key in CANONICAL_CATEGORY_MAP:
        return CANONICAL_CATEGORY_MAP[key]
    # Substring fallback for apparel categories
    for sub, target in [
        ("dress", "Dresses"),
        ("jean", "Jeans"),
        ("trouser", "Trousers"),
        ("pant", "Trousers"),
        ("short", "Trousers"),
        ("skirt", "Skirts"),
        ("shirt", "Shirts"),
        ("blouse", "Blouses"),
        ("sweater", "Sweaters"),
        ("hoodie", "Sweaters"),
        ("jacket", "Jackets"),
        ("coat", "Jackets"),
        ("blazer", "Jackets"),
        ("boot", "Shoes"),
        ("shoe", "Shoes"),
        ("sneaker", "Shoes"),
        ("sandal", "Shoes"),
        ("heel", "Shoes"),
        ("pump", "Shoes"),
        ("bag", "Bags"),
        ("tote", "Bags"),
        ("clutch", "Bags"),
        ("backpack", "Bags"),
        ("top", "Tops"),
        ("sunglass", "Accessories"),
        ("watch", "Accessories"),
        ("earring", "Accessories"),
        ("necklace", "Accessories"),
        ("bracelet", "Accessories"),
        ("hat", "Accessories"),
        ("scarf", "Accessories"),
        ("belt", "Accessories"),
    ]:
        if sub in key:
            return target
    return None


def fetch_polyvore_rows(max_rows: int = 2200, batch_size: int = 100) -> List[Dict]:
    rows = []
    with httpx.Client(timeout=25.0, follow_redirects=True) as client:
        for offset in range(0, max_rows, batch_size):
            url = (
                f"https://datasets-server.huggingface.co/rows"
                f"?dataset=Marqo/polyvore&config=default&split=data&offset={offset}&length={batch_size}"
            )
            resp = client.get(url)
            if resp.status_code != 200:
                print(f"[WARN] HF API offset={offset} status={resp.status_code}")
                continue
            batch = resp.json().get("rows", [])
            if not batch:
                break
            rows.extend(batch)
            print(f"  Fetched {len(rows)} metadata rows from Marqo/polyvore...")
    return rows


def download_image_task(item: Dict) -> Optional[Dict]:
    img_url = item["image_url"]
    out_path = IMAGES_DIR / f"{item['item_id']}.jpg"
    if out_path.exists() and out_path.stat().st_size > 200:
        item["image_file"] = str(out_path.relative_to(DATA_DIR))
        return item
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            r = client.get(img_url)
            if r.status_code == 200 and len(r.content) > 200:
                out_path.write_bytes(r.content)
                # Verify image opens cleanly
                with Image.open(out_path) as im:
                    im.verify()
                item["image_file"] = str(out_path.relative_to(DATA_DIR))
                return item
    except Exception:
        if out_path.exists():
            out_path.unlink(missing_ok=True)
    return None


def extract_features_for_items(items: List[Dict]) -> Tuple[Dict[str, np.ndarray], Dict[str, np.ndarray]]:
    print("Extracting ResNet-18 (512-dim) & deterministic 128-dim visual features...")
    from ml.embeddings.vision_encoder import deterministic_visual_features

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    backbone = resnet18(weights=ResNet18_Weights.DEFAULT)
    backbone.fc = torch.nn.Identity()
    backbone.eval().to(device)

    transform = T.Compose([
        T.Resize((224, 224)),
        T.ToTensor(),
        T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    resnet_feats: Dict[str, np.ndarray] = {}
    vis128_feats: Dict[str, np.ndarray] = {}

    batch_tensors = []
    batch_ids = []

    with torch.no_grad():
        for idx, it in enumerate(items):
            img_path = DATA_DIR / it["image_file"]
            img_bytes = img_path.read_bytes()
            vis128_feats[it["item_id"]] = deterministic_visual_features(img_bytes)

            pil_img = Image.open(img_path).convert("RGB")
            batch_tensors.append(transform(pil_img))
            batch_ids.append(it["item_id"])

            if len(batch_tensors) == 32 or idx == len(items) - 1:
                tensor_batch = torch.stack(batch_tensors).to(device)
                feats = backbone(tensor_batch).cpu().numpy().astype(np.float32)
                for iid, f in zip(batch_ids, feats):
                    norm = np.linalg.norm(f)
                    resnet_feats[iid] = f / max(norm, 1e-6)
                batch_tensors.clear()
                batch_ids.clear()

    return resnet_feats, vis128_feats


def main(max_rows: int = 2000, min_outfit_items: int = 3):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    print("=== Downloading Polyvore Outfits Subset (Marqo/polyvore) ===")
    raw_rows = fetch_polyvore_rows(max_rows=max_rows)

    candidates = []
    for entry in raw_rows:
        row = entry.get("row", {})
        raw_cat = row.get("category", "")
        mapped_cat = map_polyvore_category(raw_cat)
        if not mapped_cat:
            continue
        item_id = str(row.get("item_ID", "")).strip()
        if "_" not in item_id:
            continue
        outfit_id = "_".join(item_id.split("_")[:-1])
        img_obj = row.get("image", {})
        img_url = img_obj.get("src") if isinstance(img_obj, dict) else None
        if not img_url:
            continue

        candidates.append({
            "item_id": item_id,
            "outfit_id": outfit_id,
            "raw_category": raw_cat,
            "category": mapped_cat,
            "text": str(row.get("text", "")).strip() or raw_cat,
            "image_url": img_url,
        })

    print(f"Filtered to {len(candidates)} apparel items across outfits.")

    # Group by outfit and filter outfits with >= min_outfit_items
    by_outfit = defaultdict(list)
    for c in candidates:
        by_outfit[c["outfit_id"]].append(c)

    valid_items_to_dl = []
    for oid, group in by_outfit.items():
        if len(group) >= min_outfit_items:
            valid_items_to_dl.extend(group)

    print(f"Retained {len(valid_items_to_dl)} items from outfits with >= {min_outfit_items} garments. Downloading images...")

    downloaded: List[Dict] = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(download_image_task, it) for it in valid_items_to_dl]
        for fut in as_completed(futures):
            res = fut.result()
            if res is not None:
                downloaded.append(res)

    # Re-verify outfit sizes after downloads
    final_by_outfit = defaultdict(list)
    for it in downloaded:
        final_by_outfit[it["outfit_id"]].append(it)

    final_items: List[Dict] = []
    final_outfits: List[Dict] = []
    for oid, group in sorted(final_by_outfit.items()):
        if len(group) >= min_outfit_items:
            group.sort(key=lambda x: x["item_id"])
            final_items.extend(group)
            final_outfits.append({
                "outfit_id": oid,
                "item_ids": [g["item_id"] for g in group],
            })

    # Disjoint outfit-level train/val/test split (70% / 15% / 15%)
    rng = random.Random(42)
    shuffled_outfits = list(final_outfits)
    rng.shuffle(shuffled_outfits)
    n_total = len(shuffled_outfits)
    n_train = int(0.70 * n_total)
    n_val = int(0.15 * n_total)

    splits = {
        "train": shuffled_outfits[:n_train],
        "val": shuffled_outfits[n_train:n_train + n_val],
        "test": shuffled_outfits[n_train + n_val:],
    }

    # Remove volatile signed image URLs before saving metadata
    for it in final_items:
        it.pop("image_url", None)

    (DATA_DIR / "items.json").write_text(json.dumps(final_items, indent=2), encoding="utf-8")
    (DATA_DIR / "outfits_splits.json").write_text(json.dumps(splits, indent=2), encoding="utf-8")

    resnet_feats, vis128_feats = extract_features_for_items(final_items)
    torch.save(resnet_feats, DATA_DIR / "resnet18_features.pt")
    torch.save(vis128_feats, DATA_DIR / "visual128_features.pt")

    print(
        f"Done! Saved {len(final_items)} real Polyvore items across {len(final_outfits)} outfits "
        f"(train={len(splits['train'])}, val={len(splits['val'])}, test={len(splits['test'])}) in {DATA_DIR}"
    )


if __name__ == "__main__":
    main()
