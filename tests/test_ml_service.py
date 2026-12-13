import io
import torch
import numpy as np
from PIL import Image
from fastapi.testclient import TestClient

from ml.main import app as ml_app
from ml.models.attention import OutfitTransformerCompatibility
from ml.embeddings.vision_encoder import extract_embedding, extract_visual_metrics
from ml.services.color_extractor import extract_colors
from ml.services.clothing_classifier import classify_clothing

ml_client = TestClient(ml_app)

def create_test_image_bytes():
    img = Image.new('RGB', (120, 120), color=(180, 40, 40))
    buf = io.BytesIO()
    img.save(buf, format='JPEG')
    return buf.getvalue()

def test_ml_health_and_model_info():
    r1 = ml_client.get("/health")
    assert r1.status_code == 200
    assert r1.json()["status"] == "ok"

    r2 = ml_client.get("/model-info")
    assert r2.status_code == 200
    assert "OutfitTransformerCompatibility" in r2.json()["model_name"]

def test_pytorch_self_attention_model():
    model = OutfitTransformerCompatibility()
    model.eval()

    sample_items = [
        {"category": "tops", "dominant_color": "white", "style": "casual", "occasion": "college", "season": "all-season", "embedding": [0.1]*128},
        {"category": "jeans", "dominant_color": "blue", "style": "casual", "occasion": "college", "season": "all-season", "embedding": [0.2]*128},
        {"category": "shoes", "dominant_color": "white", "style": "casual", "occasion": "college", "season": "all-season", "embedding": [0.1]*128}
    ]

    tensors = [model.encode_item(it) for it in sample_items]
    seq = torch.stack(tensors).unsqueeze(0)
    score, attn_weights = model(seq)

    assert score.shape == (1, 1)
    val = float(score.item())
    assert 0.0 <= val <= 1.0
    assert attn_weights.shape == (1, 3, 3)

def test_color_and_feature_extraction():
    img_bytes = create_test_image_bytes()
    colors = extract_colors(img_bytes)
    assert colors["dominant_color"] in ["red", "maroon", "pink", "orange"]
    assert len(colors["palette"]) > 0

    features = extract_visual_metrics(img_bytes)
    assert "brightness" in features
    assert "contrast" in features

    emb = extract_embedding(img_bytes)
    assert len(emb) == 128
    assert abs(np.linalg.norm(emb) - 1.0) < 1e-4

def test_ml_api_compatibility_and_similarity():
    req = {
        "items": [
            {"category": "tops", "dominant_color": "black", "style": "casual"},
            {"category": "jeans", "dominant_color": "blue", "style": "casual"}
        ],
        "target_occasion": "college",
        "target_style": "casual"
    }
    r = ml_client.post("/compatibility", json=req)
    assert r.status_code == 200
    data = r.json()
    assert "overall_score" in data
    assert "attention_score" in data
    assert len(data["explanations"]) > 0


def test_outfit_transformer_cir_and_target_token():
    model = OutfitTransformerCompatibility()
    model.eval()
    partial = [
        {"category": "shirts", "dominant_color": "white", "embedding": [0.1] * 128},
        {"category": "jeans", "dominant_color": "blue", "embedding": [0.2] * 128},
    ]
    seq = torch.stack([model.encode_item(it) for it in partial]).unsqueeze(0)
    target_tok = model.encode_target_token(target_desc="white leather sneakers", target_category="shoes").unsqueeze(0)
    target_emb = model.forward_cir(seq, target_tok)
    assert target_emb.shape == (1, 128)

    cir_req = {
        "partial_outfit": [{"id": 1, "category": "Tops", "dominant_color": "white", "embedding": [0.1] * 128}],
        "candidates": [
            {"id": 2, "category": "Shoes", "subcategory": "White Sneakers", "dominant_color": "white", "embedding": [0.1] * 128},
            {"id": 3, "category": "Jeans", "subcategory": "Blue Denim", "dominant_color": "blue", "embedding": [0.2] * 128},
        ],
        "target_category": "Shoes",
        "target_description": "white sneakers",
        "top_k": 2,
    }
    r = ml_client.post("/cir", json=cir_req)
    assert r.status_code == 200
    matches = r.json()["matches"]
    assert len(matches) == 1
    assert matches[0]["item"]["category"] == "Shoes"

    # Strict type check: asking for Bags when only Shoes/Jeans exist must return empty, not random Shoes/Jeans
    cir_req_bags = dict(cir_req, target_category="Bags", target_description="leather handbag")
    r_bags = ml_client.post("/cir", json=cir_req_bags)
    assert r_bags.status_code == 200
    assert r_bags.json()["matches"] == []

    # When partial outfit already has a Dress, "Any" ("") must not pair with another Top/Bottom/Dress
    cir_req_dress = {
        "partial_outfit": [{"id": 10, "category": "Dresses", "dominant_color": "red", "style": "party", "embedding": [0.1] * 128}],
        "candidates": [
            {"id": 11, "category": "Tops", "dominant_color": "white", "style": "party", "embedding": [0.1] * 128},
            {"id": 12, "category": "Jeans", "dominant_color": "blue", "style": "party", "embedding": [0.1] * 128},
            {"id": 13, "category": "Shoes", "dominant_color": "black", "style": "party", "embedding": [0.1] * 128},
        ],
        "target_category": "",
        "target_description": "",
        "top_k": 4,
    }
    r_dress = ml_client.post("/cir", json=cir_req_dress)
    assert r_dress.status_code == 200
    dress_matches = r_dress.json()["matches"]
    assert len(dress_matches) == 1
    assert dress_matches[0]["item"]["category"] == "Shoes"
