import json
from pathlib import Path
from typing import Any, Dict, List
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ml.compatibility.evaluator import find_similar_items
from ml.embeddings.vision_encoder import extract_embedding, extract_resnet_embedding, extract_visual_metrics
from ml.recommendation.scorer import retrieve_complementary_items, score_outfit
from ml.services.clothing_classifier import classify_clothing
from ml.services.color_extractor import extract_colors

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"

app = FastAPI(
    title="AI Wardrobe Intelligence ML Engine",
    description="Computer Vision, ResNet-18 Embeddings, OutfitTransformer Compatibility & CIR Retrieval Services",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CompatibilityRequest(BaseModel):
    items: List[Dict[str, Any]]
    target_occasion: str = ""
    target_style: str = ""


class CIRRequest(BaseModel):
    partial_outfit: List[Dict[str, Any]]
    candidates: List[Dict[str, Any]]
    target_description: str = ""
    target_category: str = ""
    top_k: int = 6


class SimilarityRequest(BaseModel):
    target_embedding: List[float]
    candidates: List[Dict[str, Any]]
    top_k: int = 5
    threshold: float = 0.90


def _read_training_metrics() -> Dict[str, Any]:
    metrics_path = MODELS_DIR / "training_metrics.json"
    if metrics_path.exists():
        try:
            return json.loads(metrics_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


@app.get("/health")
def health():
    metrics = _read_training_metrics()
    trained = (MODELS_DIR / "outfit_transformer_cir.pt").exists() or (MODELS_DIR / "outfit_transformer_cp.pt").exists()
    return {
        "status": "ok",
        "service": "ml_engine",
        "framework": "PyTorch 2.x + TorchVision ResNet-18 + OpenCV + Scikit-Learn + FAISS",
        "transformer_module": "OutfitTransformerCompatibility (WACV 2023 Outfit & Target Item Tokens)",
        "trained_on_dataset": metrics.get("dataset", "Initialized Prototype") if trained else "Initialized Prototype",
        "checkpoints_loaded": trained,
        "embedding_dimension": 128,
        "embedding_mode": "128-dim visual descriptor + ResNet-18 (512-dim) OutfitTransformer fusion",
    }


@app.get("/model-info")
def model_info():
    metrics = _read_training_metrics()
    return {
        "model_name": "OutfitTransformerCompatibility (WACV 2023)",
        "layers": [
            "Image Encoder E_img: Pretrained ResNet-18 (512 -> 64) + 128-dim Visual Descriptor",
            "Text & Attribute Encoder E_text: Learned Token Hash Encoder (64 dims) + Category/Color/Style Embeddings",
            "Task Tokens: Learnable Outfit Token x_Outfit (CP) & Target Item Token s = [x_Img || E_text(T)] (CIR)",
            "Set Transformer Encoder: 2x MultiheadAttention Blocks (4 heads, d_model=128, unordered set)",
            "CP Head: MLP + Sigmoid Focal Loss (gamma=2.0)",
            "CIR Head: Target & Candidate Metric Projections trained with Set-Wise Ranking Loss (L_All + L_Hard)",
        ],
        "output_range": "[0.0, 100.0]",
        "explainability": "Returns inter-item attention weight matrix, target-token CIR similarity, and semantic factors",
        "training_metrics": metrics,
    }


@app.post("/analyze")
async def analyze_image(file: UploadFile = File(...)):
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Empty image uploaded.")

        color_info = extract_colors(content, n_colors=3)
        class_info = classify_clothing(content, dominant_color=color_info["dominant_color"])
        visual_metrics = extract_visual_metrics(content)
        embedding = extract_embedding(content)
        resnet_embedding = extract_resnet_embedding(content)

        return {
            "category": class_info["category"],
            "subcategory": class_info["subcategory"],
            "confidence": class_info["confidence"],
            "classifier_source": class_info.get("classifier_source", "cv_heuristic"),
            "style": class_info["style"],
            "occasion": class_info["occasion"],
            "season": class_info["season"],
            "dominant_color": color_info["dominant_color"],
            "dominant_hex": color_info["dominant_hex"],
            "secondary_colors": color_info["secondary_colors"],
            "palette": color_info["palette"],
            "pattern": visual_metrics["pattern"],
            "brightness": visual_metrics["brightness"],
            "saturation": visual_metrics["saturation"],
            "contrast": visual_metrics["contrast"],
            "embedding": embedding,
            "resnet_embedding": resnet_embedding,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image analysis error: {str(e)}")


@app.post("/embed")
async def embed_image(file: UploadFile = File(...)):
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Empty image uploaded.")
        v = extract_embedding(content)
        return {
            "embedding": v,
            "dimension": len(v),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding error: {str(e)}")


@app.post("/compatibility")
def evaluate_compatibility(req: CompatibilityRequest):
    try:
        return score_outfit(
            items=req.items,
            target_occasion=req.target_occasion,
            target_style=req.target_style,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Compatibility scoring error: {str(e)}")


@app.post("/cir")
def complementary_item_retrieval(req: CIRRequest):
    """OutfitTransformer Target-Item Token Complementary Retrieval (Paper Section 3.2)."""
    try:
        matches = retrieve_complementary_items(
            partial_outfit=req.partial_outfit,
            candidate_items=req.candidates,
            target_description=req.target_description,
            target_category=req.target_category,
            top_k=req.top_k,
        )
        return {"matches": matches}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CIR retrieval error: {str(e)}")


@app.post("/similarity")
def evaluate_similarity(req: SimilarityRequest):
    try:
        results = find_similar_items(
            target_embedding=req.target_embedding,
            candidate_items=req.candidates,
            top_k=req.top_k,
            duplicate_threshold=req.threshold,
        )
        return {"matches": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Similarity error: {str(e)}")
