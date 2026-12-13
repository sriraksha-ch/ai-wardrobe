import json
from pathlib import Path
from fastapi import APIRouter

router = APIRouter(prefix="/api/evaluation", tags=["Academic Evaluation Framework"])

METRICS_PATH = Path(__file__).resolve().parents[3] / "models" / "training_metrics.json"


@router.get("/framework")
def get_evaluation_framework():
    trained_metrics = {}
    if METRICS_PATH.exists():
        try:
            trained_metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        except Exception:
            trained_metrics = {}

    is_trained = bool(trained_metrics)
    cp_metrics = trained_metrics.get("compatibility_prediction", {})
    cir_metrics = trained_metrics.get("complementary_item_retrieval", {})
    cls_metrics = trained_metrics.get("category_classifier", {})

    return {
        "project_title": "OutfitTransformer-Powered AI Wardrobe & Personal Shopping System",
        "base_paper": "OutfitTransformer: Learning Outfit Representations for Fashion Recommendation (Sarkar et al., WACV 2023)",
        "status": "Trained on Polyvore Outfits Dataset (End-to-End Inference Active)" if is_trained else "Prototype Mode",
        "dataset": {
            "name": trained_metrics.get("dataset", "Polyvore Outfits Subset (Marqo/polyvore)"),
            "total_items": trained_metrics.get("total_items", 0),
            "total_outfits": trained_metrics.get("total_outfits", 0),
            "splits": trained_metrics.get("splits", {}),
            "training_seconds": trained_metrics.get("training_seconds", 0),
        },
        "metrics": {
            "classification_accuracy": {
                "metric": "Top-1 and Top-3 Categorical Accuracy",
                "target_benchmark": "Polyvore Apparel Categories (ResNet-18 Classifier)",
                "measured": cls_metrics if cls_metrics else "Pending training run",
            },
            "outfit_compatibility": {
                "metric": "Compatibility Prediction (CP) AUC-ROC & FITB Accuracy",
                "model_architecture": "OutfitTransformer (Learnable Outfit Token x_Outfit + Sigmoid Focal Loss + 2x MultiheadAttention)",
                "measured": cp_metrics if cp_metrics else "Pending training run",
            },
            "complementary_item_retrieval": {
                "metric": "FAISS CIR Recall@K (R@1, R@5, R@10, R@30) & FITB Accuracy",
                "model_architecture": "OutfitTransformer Target Item Token s = [x_Img || E_text(T)] trained with Set-Wise Outfit Ranking Loss (L_All + L_Hard)",
                "measured": cir_metrics if cir_metrics else "Pending training run",
            },
            "decision_support_mcda": {
                "metric": "Multi-Criteria Decision Analysis (Cost-per-wear + Gap Filling + Combination Expansion - Duplicate Overlap)",
                "verdict_thresholds": "BUY (>= 66), MAYBE (46-65), SKIP (< 46)",
            },
        },
        "checkpoints": trained_metrics.get("checkpoints", []),
    }
