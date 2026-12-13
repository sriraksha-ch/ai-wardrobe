import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image
import torch
import torch.nn as nn

from ml.embeddings.vision_encoder import extract_resnet_embedding

MODELS_DIR = Path(__file__).resolve().parents[2] / "models"
CLASSIFIER_CKPT = MODELS_DIR / "category_classifier_resnet18.pt"


class _ResNetCategoryHead(nn.Module):
    def __init__(self, in_dim: int = 512, num_classes: int = 12):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Dropout(0.25),
            nn.Linear(256, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


_classifier_head: Optional[_ResNetCategoryHead] = None
_classifier_classes: List[str] = []


def _load_trained_classifier() -> Tuple[Optional[_ResNetCategoryHead], List[str]]:
    global _classifier_head, _classifier_classes
    if _classifier_head is not None and _classifier_classes:
        return _classifier_head, _classifier_classes

    if CLASSIFIER_CKPT.exists():
        try:
            ckpt = torch.load(CLASSIFIER_CKPT, map_location="cpu", weights_only=False)
            classes = ckpt["classes"]
            head = _ResNetCategoryHead(in_dim=512, num_classes=len(classes))
            head.load_state_dict(ckpt["state_dict"])
            head.eval()
            _classifier_head = head
            _classifier_classes = classes
            return _classifier_head, _classifier_classes
        except Exception:
            pass
    return None, []


def _infer_attributes(
    category: str,
    dominant_color: str,
    mean_brightness: float,
    mean_saturation: float,
    edge_energy: float,
) -> Tuple[str, str, str, str]:
    """Maps predicted category + visual signals into rich subcategory, style, occasion, and season."""
    cat = category.lower().strip()
    col = dominant_color.lower().strip()

    if cat == "shoes":
        if mean_brightness > 175 and col in ["white", "cream", "gray"]:
            return "Classic Sneakers", "casual", "college", "all-season"
        if col in ["black", "brown"]:
            return "Structured Leather Footwear", "formal", "work", "all-season"
        return "Casual Sneakers / Boots", "athleisure", "casual outing", "all-season"

    if cat == "bags":
        if col in ["black", "brown", "beige"]:
            return "Structured Tote / Handbag", "smart casual", "work", "all-season"
        return "Everyday Day Bag", "casual", "college", "all-season"

    if cat == "accessories":
        return "Fashion Accessory", "casual", "casual outing", "all-season"

    if cat == "dresses":
        if mean_saturation > 70 or col in ["red", "maroon", "purple", "black"]:
            return "Evening / Cocktail Dress", "party", "party", "summer"
        return "Day Dress", "casual", "date night", "summer"

    if cat == "skirts":
        return "Pleated / A-Line Skirt", "casual", "casual outing", "summer"

    if cat == "jeans":
        return "Denim Jeans", "casual", "college", "all-season"

    if cat == "trousers":
        if col in ["black", "gray", "beige", "brown", "cream", "navy"]:
            return "Tailored Chinos / Trousers", "smart casual", "work", "all-season"
        return "Casual Trousers", "casual", "casual outing", "all-season"

    if cat in ("jackets", "sweaters"):
        if col in ["black", "blue", "navy"]:
            return ("Denim / Bomber Jacket" if cat == "jackets" else "Knit Pullover Sweater"), "streetwear", "casual outing", "winter"
        return ("Tailored Blazer / Coat" if cat == "jackets" else "Classic Sweater"), "smart casual", "work", "winter"

    if cat == "shirts":
        if col in ["white", "blue", "navy", "gray", "cream"]:
            return "Button-Down Shirt", "smart casual", "work", "all-season"
        return "Casual Oxford Shirt", "smart casual", "college", "all-season"

    if cat == "blouses":
        return "Tailored Blouse", "smart casual", "work", "all-season"

    if cat == "t-shirts":
        if edge_energy > 28:
            return "Graphic Streetwear T-Shirt", "streetwear", "college", "all-season"
        return "Cotton Crewneck T-Shirt", "casual", "college", "all-season"

    # Tops fallback
    if edge_energy > 28:
        return "Graphic Streetwear Top", "streetwear", "college", "all-season"
    return "Everyday Casual Top", "casual", "college", "all-season"


def classify_clothing(image_bytes: bytes, dominant_color: str = "unknown") -> Dict[str, Any]:
    """
    Hybrid Neural + Visual Computer Vision Classifier:
    1. Uses the Polyvore-trained ResNet-18 Category Classifier when available and image has structure.
    2. Falls back gracefully to aspect-ratio/edge silhouette heuristics on flat synthetic images.
    """
    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    w, h = pil_img.size
    aspect_ratio = float(h) / max(w, 1)

    cv_img = cv2.cvtColor(np.asarray(pil_img.resize((100, 100))), cv2.COLOR_RGB2GRAY)
    hsv_img = cv2.cvtColor(np.asarray(pil_img.resize((100, 100))), cv2.COLOR_RGB2HSV)

    mean_saturation = float(hsv_img[:, :, 1].mean())
    mean_brightness = float(hsv_img[:, :, 2].mean())

    sobelx = cv2.Sobel(cv_img, cv2.CV_32F, 1, 0, ksize=3)
    sobely = cv2.Sobel(cv_img, cv2.CV_32F, 0, 1, ksize=3)
    edge_energy = float(np.sqrt(sobelx**2 + sobely**2).mean())

    classifier_source = "cv_heuristic"
    category = None
    confidence = 0.85

    # Run trained Polyvore ResNet-18 classifier on non-uniform real images
    head, classes = _load_trained_classifier()
    if head is not None and classes and float(cv_img.std()) > 3.0:
        try:
            feat = extract_resnet_embedding(image_bytes)
            feat_t = torch.tensor(feat, dtype=torch.float32).unsqueeze(0)
            with torch.no_grad():
                probs = torch.softmax(head(feat_t), dim=-1).squeeze(0)
                conf_val, pred_idx = torch.max(probs, dim=0)
            category = classes[int(pred_idx.item())]
            confidence = round(max(0.55, float(conf_val.item())), 2)
            classifier_source = "resnet18_polyvore"
        except Exception:
            category = None

    # Fallback heuristic if checkpoint absent or uniform synthetic image
    if category is None:
        _, thresh = cv2.threshold(cv_img, 240, 255, cv2.THRESH_BINARY_INV)
        top_half = thresh[:50, :].mean()
        bottom_half = thresh[50:, :].mean()

        if aspect_ratio < 0.65:
            category = "Shoes"
            confidence = 0.88
        elif aspect_ratio < 0.90:
            category = "Bags" if w > h * 1.2 else "Accessories"
            confidence = 0.84
        elif aspect_ratio > 1.6:
            category = "Dresses"
            confidence = 0.89
        elif aspect_ratio > 1.25:
            if bottom_half > top_half * 1.3:
                category = "Skirts"
            elif dominant_color in ["blue", "navy"]:
                category = "Jeans"
            else:
                category = "Trousers"
            confidence = 0.86
        else:
            if edge_energy > 40:
                category = "Jackets"
            elif top_half > 150:
                category = "Shirts"
            else:
                category = "Tops"
            confidence = 0.87

    subcategory, style, occasion, season = _infer_attributes(
        category, dominant_color, mean_brightness, mean_saturation, edge_energy
    )

    return {
        "category": category,
        "subcategory": subcategory,
        "style": style,
        "occasion": occasion,
        "season": season,
        "confidence": confidence,
        "aspect_ratio": round(aspect_ratio, 2),
        "classifier_source": classifier_source,
    }
