import io
from typing import Any, Dict, List, Tuple
import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

NAMED_COLORS = [
    ("black", (25, 25, 25)),
    ("white", (245, 245, 245)),
    ("gray", (128, 128, 128)),
    ("navy", (20, 30, 70)),
    ("blue", (45, 110, 200)),
    ("beige", (225, 210, 185)),
    ("cream", (250, 245, 230)),
    ("brown", (110, 65, 40)),
    ("red", (205, 40, 40)),
    ("maroon", (120, 20, 30)),
    ("green", (40, 150, 65)),
    ("olive", (105, 115, 50)),
    ("yellow", (235, 200, 35)),
    ("pink", (235, 130, 160)),
    ("purple", (130, 50, 150)),
    ("orange", (235, 120, 35)),
]


def closest_color_name(rgb: Tuple[int, int, int]) -> str:
    r, g, b = rgb
    best_name = "unknown"
    min_dist = float("inf")
    for name, (cr, cg, cb) in NAMED_COLORS:
        d = 0.3 * (r - cr) ** 2 + 0.59 * (g - cg) ** 2 + 0.11 * (b - cb) ** 2
        if d < min_dist:
            min_dist = d
            best_name = name
    return best_name


def rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def extract_colors(image_bytes: bytes, n_colors: int = 3) -> Dict[str, Any]:
    """
    Extracts dominant and secondary colors using K-Means clustering in RGB space,
    while aggressively filtering studio white/off-white catalog backgrounds.
    """
    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    pil_img = pil_img.resize((64, 64))
    arr = np.asarray(pil_img).astype(np.float32)

    # Prefer center region foreground if image appears to have a studio background border
    corners = np.concatenate([
        arr[:4, :4].reshape(-1, 3),
        arr[:4, -4:].reshape(-1, 3),
        arr[-4:, :4].reshape(-1, 3),
        arr[-4:, -4:].reshape(-1, 3),
    ], axis=0)
    corner_brightness = corners.mean()

    if corner_brightness > 225:
        pixels = arr[8:56, 8:56].reshape(-1, 3)
    else:
        pixels = arr.reshape(-1, 3)

    brightness = pixels.mean(axis=1)
    chroma = pixels.max(axis=1) - pixels.min(axis=1)
    # Mask out neutral white/near-white studio backdrop pixels
    fg_mask = ~((brightness > 225) & (chroma < 24)) & (brightness > 6)
    if fg_mask.sum() > 120:
        pixels_to_cluster = pixels[fg_mask]
    else:
        mask = (brightness < 250) & (brightness > 5)
        pixels_to_cluster = pixels[mask] if mask.sum() > 100 else pixels

    k = min(n_colors, max(1, len(np.unique(pixels_to_cluster, axis=0))))
    kmeans = KMeans(n_clusters=k, n_init=3, random_state=42)
    kmeans.fit(pixels_to_cluster)

    counts = np.bincount(kmeans.labels_)
    total = counts.sum()
    order = np.argsort(counts)[::-1]

    palette = []
    for idx in order:
        center = kmeans.cluster_centers_[idx]
        rgb = (int(center[0]), int(center[1]), int(center[2]))
        name = closest_color_name(rgb)
        pct = round(float(counts[idx]) / max(1, total) * 100, 1)
        palette.append({
            "name": name,
            "hex": rgb_to_hex(rgb),
            "percentage": pct,
        })

    dominant_color = palette[0]["name"] if palette else "black"
    dominant_hex = palette[0]["hex"] if palette else "#000000"
    secondary_colors = [p["name"] for p in palette[1:] if p["name"] != dominant_color]

    return {
        "dominant_color": dominant_color,
        "dominant_hex": dominant_hex,
        "secondary_colors": secondary_colors,
        "palette": palette,
    }
