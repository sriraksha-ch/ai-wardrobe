import numpy as np
from typing import List, Dict, Any, Tuple

def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    a = np.asarray(v1, dtype=np.float32)
    b = np.asarray(v2, dtype=np.float32)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def find_similar_items(
    target_embedding: List[float],
    candidate_items: List[Dict[str, Any]],
    top_k: int = 5,
    duplicate_threshold: float = 0.90
) -> List[Dict[str, Any]]:
    results = []
    for item in candidate_items:
        emb = item.get('embedding')
        if not emb:
            continue
        sim = cosine_similarity(target_embedding, emb)
        is_dup = sim >= duplicate_threshold
        results.append({
            'item': item,
            'similarity': round(sim, 4),
            'similarity_pct': round(sim * 100.0, 1),
            'is_duplicate': is_dup
        })
    results.sort(key=lambda x: x['similarity'], reverse=True)
    return results[:top_k]
