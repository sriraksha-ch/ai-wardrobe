import json
import numpy as np
from typing import List, Dict, Any, Tuple
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

class WardrobeVectorIndex:
    """
    In-memory Vector Store for user wardrobe item visual embeddings.
    Uses FAISS IndexFlatIP (Inner Product over L2-normalized vectors = Cosine Similarity),
    with automatic graceful fallback to NumPy dot-product.
    """
    def __init__(self, dimension: int = 128):
        self.dimension = dimension

    def search_similar(
        self,
        query_embedding: List[float],
        items: List[Dict[str, Any]],
        top_k: int = 5,
        threshold: float = 0.90
    ) -> List[Dict[str, Any]]:
        valid_items = [it for it in items if it.get('embedding')]
        if not valid_items or not query_embedding:
            return []

        q = np.asarray(query_embedding, dtype=np.float32).reshape(1, -1)
        q_norm = np.linalg.norm(q)
        if q_norm > 1e-6:
            q = q / q_norm

        vectors = []
        item_map = []
        for it in valid_items:
            emb = it['embedding']
            if isinstance(emb, str):
                try:
                    emb = json.loads(emb)
                except Exception:
                    continue
            v = np.asarray(emb, dtype=np.float32)
            if len(v) != self.dimension:
                continue
            v_norm = np.linalg.norm(v)
            if v_norm > 1e-6:
                v = v / v_norm
            vectors.append(v)
            item_map.append(it)

        if not vectors:
            return []

        matrix = np.vstack(vectors)

        if FAISS_AVAILABLE:
            try:
                index = faiss.IndexFlatIP(self.dimension)
                index.add(matrix)
                k_search = min(top_k, len(item_map))
                distances, indices = index.search(q, k_search)
                
                results = []
                for score, idx in zip(distances[0], indices[0]):
                    if idx < 0 or idx >= len(item_map):
                        continue
                    sim = float(score)
                    results.append({
                        'item': item_map[idx],
                        'similarity': round(sim, 4),
                        'similarity_pct': round(sim * 100.0, 1),
                        'is_duplicate': sim >= threshold
                    })
                return results
            except Exception:
                pass

        # NumPy Cosine Similarity fallback
        sims = np.dot(matrix, q.T).flatten()
        ranked_indices = np.argsort(sims)[::-1][:top_k]
        
        results = []
        for idx in ranked_indices:
            sim = float(sims[idx])
            results.append({
                'item': item_map[idx],
                'similarity': round(sim, 4),
                'similarity_pct': round(sim * 100.0, 1),
                'is_duplicate': sim >= threshold
            })
        return results

    def find_all_duplicates(
        self,
        items: List[Dict[str, Any]],
        threshold: float = 0.86
    ) -> List[Dict[str, Any]]:
        """Identifies pairs of visually similar garments within the same category."""
        duplicate_pairs = []
        n = len(items)
        for i in range(n):
            cat1 = (items[i].get('category') or '').lower().strip()
            for j in range(i + 1, n):
                cat2 = (items[j].get('category') or '').lower().strip()
                if cat1 and cat2 and cat1 != cat2:
                    continue
                emb1 = items[i].get('embedding')
                emb2 = items[j].get('embedding')
                if not emb1 or not emb2:
                    continue
                if isinstance(emb1, str):
                    try: emb1 = json.loads(emb1)
                    except: continue
                if isinstance(emb2, str):
                    try: emb2 = json.loads(emb2)
                    except: continue
                v1 = np.asarray(emb1, dtype=np.float32)
                v2 = np.asarray(emb2, dtype=np.float32)
                norm1 = np.linalg.norm(v1)
                norm2 = np.linalg.norm(v2)
                if norm1 < 1e-6 or norm2 < 1e-6:
                    continue
                sim = float(np.dot(v1, v2) / (norm1 * norm2))
                if sim >= threshold:
                    duplicate_pairs.append({
                        'item1': items[i],
                        'item2': items[j],
                        'similarity_score': round(sim, 4),
                        'similarity_pct': round(sim * 100.0, 1),
                        'message': f"{round(sim * 100.0, 1)}% visual match"
                    })
        duplicate_pairs.sort(key=lambda p: p['similarity_score'], reverse=True)
        return duplicate_pairs

vector_store = WardrobeVectorIndex()
