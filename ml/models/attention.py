"""
OutfitTransformer: Learning Outfit Representations for Fashion Recommendation
(Based on Sarkar et al., WACV 2023)

Implements the dual-task Transformer framework:
1. Compatibility Prediction (CP):
   - Prepends a learnable `x_outfit` token to an unordered set of item embeddings F = {u_i}
     (no positional encodings since outfits are permutation-invariant sets).
   - Trained end-to-end with Sigmoid Focal Loss.
2. Complementary Item Retrieval (CIR):
   - Prepends a `target_item_token` s = [x_img_empty || E_text(T)] encoding an empty visual
     slot + target item description/category to the partial outfit F.
   - Outputs a single L2-normalized target item embedding t to retrieve compatible items via
     FAISS / cosine similarity.
   - Trained using Set-Wise Outfit Ranking Loss (L_All + L_Hard) with CP pre-training and
     curriculum negative sampling.
"""

import hashlib
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

CATEGORIES = [
    "unknown", "tops", "shirts", "t-shirts", "blouses", "sweaters", "jackets",
    "jeans", "trousers", "skirts", "dresses", "traditional wear", "shoes", "bags", "accessories"
]
COLORS = [
    "unknown", "black", "white", "gray", "navy", "blue", "beige", "brown",
    "cream", "red", "green", "olive", "yellow", "pink", "purple", "maroon", "orange"
]
STYLES = ["unknown", "casual", "formal", "smart casual", "streetwear", "ethnic", "athleisure", "minimalist", "vintage", "party"]
OCCASIONS = ["unknown", "college", "work", "casual outing", "party", "formal", "date night", "workout", "festive", "travel"]
SEASONS = ["unknown", "all-season", "summer", "winter", "monsoon", "spring"]

CAT_TO_IDX = {c: i for i, c in enumerate(CATEGORIES)}
COLOR_TO_IDX = {c: i for i, c in enumerate(COLORS)}
STYLE_TO_IDX = {s: i for i, s in enumerate(STYLES)}
OCC_TO_IDX = {o: i for i, o in enumerate(OCCASIONS)}
SEASON_TO_IDX = {s: i for i, s in enumerate(SEASONS)}

MODELS_DIR = Path(__file__).resolve().parents[2] / "models"


def tokenize_text(text: str, num_buckets: int = 2048) -> List[int]:
    """Deterministic feature-hashing tokenizer over unigrams & bigrams."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (text or "").lower()).split()
    if not cleaned:
        return [0]
    tokens = list(cleaned)
    for i in range(len(cleaned) - 1):
        tokens.append(f"{cleaned[i]}_{cleaned[i + 1]}")
    indices = []
    for tok in tokens:
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        indices.append((h % (num_buckets - 1)) + 1)
    return indices


class TextDescriptionEncoder(nn.Module):
    """Lightweight learnable text encoder E_text(T) -> 64-dim representation."""

    def __init__(self, num_buckets: int = 2048, token_dim: int = 64, out_dim: int = 64):
        super().__init__()
        self.num_buckets = num_buckets
        self.token_embed = nn.Embedding(num_buckets, token_dim, padding_idx=0)
        self.proj = nn.Sequential(
            nn.Linear(token_dim, out_dim),
            nn.LayerNorm(out_dim),
            nn.GELU(),
        )

    def encode_strings(self, texts: List[str], device: torch.device) -> torch.Tensor:
        vecs = []
        for t in texts:
            idxs = tokenize_text(t, self.num_buckets)
            idx_tensor = torch.tensor(idxs, dtype=torch.long, device=device)
            emb = self.token_embed(idx_tensor).mean(dim=0)
            vecs.append(emb)
        stacked = torch.stack(vecs, dim=0)
        return self.proj(stacked)


class SelfAttentionBlock(nn.Module):
    """Pre-norm / Post-norm Transformer encoder layer that exposes pairwise attention weights."""

    def __init__(self, embed_dim: int = 128, n_heads: int = 4, dropout: float = 0.1):
        super().__init__()
        self.attn = nn.MultiheadAttention(
            embed_dim=embed_dim, num_heads=n_heads, dropout=dropout, batch_first=True
        )
        self.norm1 = nn.LayerNorm(embed_dim)
        self.ffn = nn.Sequential(
            nn.Linear(embed_dim, embed_dim * 2),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(embed_dim * 2, embed_dim),
            nn.Dropout(dropout),
        )
        self.norm2 = nn.LayerNorm(embed_dim)

    def forward(
        self, x: torch.Tensor, key_padding_mask: Optional[torch.Tensor] = None
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        attn_out, attn_weights = self.attn(
            x, x, x, key_padding_mask=key_padding_mask, need_weights=True, average_attn_weights=True
        )
        x = self.norm1(x + attn_out)
        x = self.norm2(x + self.ffn(x))
        return x, attn_weights


class OutfitTransformerCompatibility(nn.Module):
    """
    OutfitTransformer (WACV 2023) Architecture supporting:
    - Compatibility Prediction (CP) via prepended learnable `x_outfit` token + Focal Loss
    - Complementary Item Retrieval (CIR) via `target_item_token` s = [x_img_empty || E_text(T)]
    """

    def __init__(
        self,
        visual_dim: int = 128,
        resnet_dim: int = 512,
        embed_dim: int = 128,
        n_heads: int = 4,
        num_layers: int = 2,
    ):
        super().__init__()
        self.embed_dim = embed_dim
        self.visual_dim = visual_dim
        self.resnet_dim = resnet_dim

        # Image Encoders (supports ResNet-18 512-dim AND 128-dim visual feature descriptors)
        self.resnet_proj = nn.Sequential(
            nn.Linear(resnet_dim, 64),
            nn.LayerNorm(64),
            nn.GELU(),
        )
        self.visual128_proj = nn.Sequential(
            nn.Linear(visual_dim, 64),
            nn.LayerNorm(64),
            nn.GELU(),
        )

        # Text & Categorical Encoders -> 64 dims
        self.text_encoder = TextDescriptionEncoder(num_buckets=2048, token_dim=64, out_dim=40)
        self.cat_embed = nn.Embedding(len(CATEGORIES), 12)
        self.color_embed = nn.Embedding(len(COLORS), 4)
        self.style_embed = nn.Embedding(len(STYLES), 4)
        self.occ_embed = nn.Embedding(len(OCCASIONS), 2)
        self.season_embed = nn.Embedding(len(SEASONS), 2)

        # Item Fusion: 64 (img) + 40 (text) + 24 (categorical) = 128 dims
        self.item_fusion = nn.Sequential(
            nn.Linear(128, embed_dim),
            nn.LayerNorm(embed_dim),
            nn.GELU(),
        )

        # Task-specific learnable tokens (Paper Section 3.1 & 3.2)
        self.x_outfit = nn.Parameter(torch.randn(1, 1, embed_dim) * 0.02)
        self.x_img_empty = nn.Parameter(torch.randn(1, 64) * 0.02)

        # Stack of Transformer Encoder Layers (unordered set: NO positional encoding)
        self.layers = nn.ModuleList([
            SelfAttentionBlock(embed_dim=embed_dim, n_heads=n_heads, dropout=0.1)
            for _ in range(num_layers)
        ])

        # CP Classification Head MLP (produces raw logits; sigmoid gives probability)
        self.scoring_head = nn.Sequential(
            nn.Linear(embed_dim, 64),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(64, 1),
        )

        # CIR Target Projection Head & Candidate Projection Head (metric learning space = 128)
        self.cir_target_head = nn.Sequential(
            nn.Linear(embed_dim, embed_dim),
            nn.GELU(),
            nn.Linear(embed_dim, embed_dim),
        )
        self.cir_item_head = nn.Sequential(
            nn.Linear(embed_dim, embed_dim),
            nn.GELU(),
            nn.Linear(embed_dim, embed_dim),
        )

        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Embedding):
                nn.init.normal_(m.weight, mean=0.0, std=0.05)

    def _device(self) -> torch.device:
        return self.x_outfit.device

    def encode_item_batch(
        self,
        resnet_vecs: Optional[torch.Tensor],
        vis128_vecs: Optional[torch.Tensor],
        texts: List[str],
        cat_idxs: torch.Tensor,
        color_idxs: torch.Tensor,
        style_idxs: torch.Tensor,
        occ_idxs: torch.Tensor,
        season_idxs: torch.Tensor,
    ) -> torch.Tensor:
        """Vectorized encoding of a batch of clothing items into (N, embed_dim)."""
        device = self._device()
        if resnet_vecs is not None:
            img_feat = self.resnet_proj(resnet_vecs.to(device))
        elif vis128_vecs is not None:
            img_feat = self.visual128_proj(vis128_vecs.to(device))
        else:
            img_feat = torch.zeros((len(texts), 64), dtype=torch.float32, device=device)

        txt_feat = self.text_encoder.encode_strings(texts, device=device)
        cat_feat = self.cat_embed(cat_idxs.to(device))
        col_feat = self.color_embed(color_idxs.to(device))
        sty_feat = self.style_embed(style_idxs.to(device))
        occ_feat = self.occ_embed(occ_idxs.to(device))
        sea_feat = self.season_embed(season_idxs.to(device))

        fused = torch.cat(
            [img_feat, txt_feat, cat_feat, col_feat, sty_feat, occ_feat, sea_feat], dim=-1
        )
        return self.item_fusion(fused)

    def encode_item(self, item: Dict[str, Any]) -> torch.Tensor:
        """Encodes a single item dict into a (embed_dim,) vector."""
        device = self._device()

        resnet_v = item.get("resnet_embedding")
        vis_v = item.get("embedding")

        resnet_tensor = None
        vis_tensor = None

        if resnet_v is not None and len(resnet_v) == self.resnet_dim:
            arr = np.asarray(resnet_v, dtype=np.float32)
            resnet_tensor = torch.from_numpy(arr).unsqueeze(0)
        else:
            if vis_v is None or len(vis_v) == 0:
                arr = np.zeros(self.visual_dim, dtype=np.float32)
            else:
                arr = np.asarray(vis_v, dtype=np.float32)
                if len(arr) < self.visual_dim:
                    arr = np.pad(arr, (0, self.visual_dim - len(arr)))
                elif len(arr) > self.visual_dim:
                    arr = arr[: self.visual_dim]
            vis_tensor = torch.from_numpy(arr).unsqueeze(0)

        text_parts = [
            str(item.get("text", "")),
            str(item.get("subcategory", "")),
            str(item.get("raw_category", "")),
            str(item.get("category", "")),
            str(item.get("dominant_color", "")),
        ]
        text_str = " ".join(p for p in text_parts if p).strip() or "clothing"

        cat_idx = torch.tensor([CAT_TO_IDX.get(str(item.get("category", "")).lower(), 0)], dtype=torch.long)
        col_idx = torch.tensor([COLOR_TO_IDX.get(str(item.get("dominant_color", "")).lower(), 0)], dtype=torch.long)
        sty_idx = torch.tensor([STYLE_TO_IDX.get(str(item.get("style", "")).lower(), 0)], dtype=torch.long)
        occ_idx = torch.tensor([OCC_TO_IDX.get(str(item.get("occasion", "")).lower(), 0)], dtype=torch.long)
        sea_idx = torch.tensor([SEASON_TO_IDX.get(str(item.get("season", "")).lower(), 0)], dtype=torch.long)

        return self.encode_item_batch(
            resnet_tensor, vis_tensor, [text_str], cat_idx, col_idx, sty_idx, occ_idx, sea_idx
        ).squeeze(0)

    def encode_target_token(self, target_desc: str, target_category: str = "") -> torch.Tensor:
        """
        Builds the OutfitTransformer Target Item Token s = [x_img_empty || E_text(T)]
        used when retrieving complementary items (Paper Section 3.2).
        """
        device = self._device()
        full_text = f"{target_category} {target_desc}".strip() or "clothing item"
        txt_feat = self.text_encoder.encode_strings([full_text], device=device)

        cat_idx = torch.tensor([CAT_TO_IDX.get(target_category.lower().strip(), 0)], dtype=torch.long, device=device)
        zero_idx = torch.zeros(1, dtype=torch.long, device=device)

        fused = torch.cat([
            self.x_img_empty.to(device),
            txt_feat,
            self.cat_embed(cat_idx),
            self.color_embed(zero_idx),
            self.style_embed(zero_idx),
            self.occ_embed(zero_idx),
            self.season_embed(zero_idx),
        ], dim=-1)
        return self.item_fusion(fused).squeeze(0)

    def _run_transformer(
        self, token_and_items: torch.Tensor, item_padding_mask: Optional[torch.Tensor] = None
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        B = token_and_items.shape[0]
        full_mask = None
        if item_padding_mask is not None:
            token_unmasked = torch.zeros((B, 1), dtype=torch.bool, device=token_and_items.device)
            full_mask = torch.cat([token_unmasked, item_padding_mask], dim=1)

        x = token_and_items
        last_attn = None
        for layer in self.layers:
            x, last_attn = layer(x, key_padding_mask=full_mask)
        return x, last_attn

    def forward_cp(
        self,
        item_sequence: torch.Tensor,
        key_padding_mask: Optional[torch.Tensor] = None,
        return_logits: bool = False,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Compatibility Prediction (CP) forward pass using the Outfit Token (Paper Sec 3.1).
        """
        B = item_sequence.shape[0]
        outfit_tok = self.x_outfit.expand(B, -1, -1)
        seq = torch.cat([outfit_tok, item_sequence], dim=1)  # (B, L+1, D)
        out, full_attn = self._run_transformer(seq, key_padding_mask)

        global_outfit_rep = out[:, 0, :]  # Output state of outfit token
        logits = self.scoring_head(global_outfit_rep)
        item_attn = full_attn[:, 1:, 1:]  # (B, L, L) item-to-item attention for explainability

        if return_logits:
            return logits, item_attn
        return torch.sigmoid(logits), item_attn

    def forward_cir(
        self,
        partial_sequence: torch.Tensor,
        target_tokens: torch.Tensor,
        key_padding_mask: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """
        Complementary Item Retrieval (CIR) forward pass using Target Item Token (Paper Sec 3.2).
        Returns L2-normalized target item embeddings t of shape (B, embed_dim).
        """
        if target_tokens.dim() == 2:
            target_tokens = target_tokens.unsqueeze(1)  # (B, 1, D)
        seq = torch.cat([target_tokens, partial_sequence], dim=1)
        out, _ = self._run_transformer(seq, key_padding_mask)
        target_state = out[:, 0, :]
        t = self.cir_target_head(target_state)
        return F.normalize(t, p=2, dim=-1)

    def project_candidate_for_cir(self, item_vectors: torch.Tensor) -> torch.Tensor:
        """Projects candidate item vectors into the normalized CIR metric space."""
        return F.normalize(self.cir_item_head(item_vectors), p=2, dim=-1)

    def forward(self, item_sequence: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """Standard compatibility inference pass returning (prob in [0,1], item_attn (B,L,L))."""
        return self.forward_cp(item_sequence, return_logits=False)


class SigmoidFocalLoss(nn.Module):
    """Focal Loss for Compatibility Prediction (Paper Section 3.1)."""

    def __init__(self, alpha: float = 0.25, gamma: float = 2.0):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        logits_flat = logits.view(-1)
        targets_flat = targets.view(-1).float()
        bce = F.binary_cross_entropy_with_logits(logits_flat, targets_flat, reduction="none")
        p = torch.sigmoid(logits_flat)
        p_t = p * targets_flat + (1.0 - p) * (1.0 - targets_flat)
        loss = bce * ((1.0 - p_t) ** self.gamma)
        if self.alpha >= 0:
            alpha_t = self.alpha * targets_flat + (1.0 - self.alpha) * (1.0 - targets_flat)
            loss = alpha_t * loss
        return loss.mean()


class SetWiseOutfitRankingLoss(nn.Module):
    """
    Set-Wise Outfit Ranking Loss (Paper Section 3.2.2, Eq. 3):
        L(t, p, N) = L(t, p, N)_All + L(t, p, N)_Hard
    """

    def __init__(self, margin: float = 0.4):
        super().__init__()
        self.margin = margin

    def forward(
        self, target_emb: torch.Tensor, pos_emb: torch.Tensor, neg_embs: torch.Tensor
    ) -> torch.Tensor:
        """
        target_emb: (B, D) L2-normalized target item embeddings
        pos_emb:    (B, D) L2-normalized positive item embeddings
        neg_embs:   (B, K, D) L2-normalized pool of negative item embeddings
        """
        d_pos = torch.norm(target_emb - pos_emb, p=2, dim=-1, keepdim=True)  # (B, 1)
        d_neg = torch.norm(target_emb.unsqueeze(1) - neg_embs, p=2, dim=-1)  # (B, K)

        hinge_all = F.relu(d_pos - d_neg + self.margin).mean(dim=-1)
        min_d_neg, _ = torch.min(d_neg, dim=-1)
        hinge_hard = F.relu(d_pos.squeeze(-1) - min_d_neg + self.margin)
        return (hinge_all + hinge_hard).mean()


def load_trained_outfit_transformer(prefer_cir: bool = True) -> Tuple[OutfitTransformerCompatibility, bool]:
    """Loads the trained OutfitTransformer checkpoint if available on disk."""
    model = OutfitTransformerCompatibility()
    candidates = [
        MODELS_DIR / "outfit_transformer_cir.pt",
        MODELS_DIR / "outfit_transformer_cp.pt",
    ]
    if not prefer_cir:
        candidates = list(reversed(candidates))

    for ckpt in candidates:
        if ckpt.exists():
            try:
                state = torch.load(ckpt, map_location="cpu", weights_only=True)
                model.load_state_dict(state, strict=False)
                model.eval()
                return model, True
            except Exception:
                pass
    model.eval()
    return model, False
