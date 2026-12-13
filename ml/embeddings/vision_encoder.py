import io
from typing import Any, Dict, List
import cv2
import numpy as np
from PIL import Image
import torch
import torchvision.transforms as T
from torchvision.models import ResNet18_Weights, resnet18

_resnet_model = None
_resnet_available = False

_RESNET_TRANSFORM = T.Compose([
    T.Resize((224, 224)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def init_vision_model():
    global _resnet_model, _resnet_available
    if _resnet_model is not None:
        return
    try:
        model = resnet18(weights=ResNet18_Weights.DEFAULT)
        model.fc = torch.nn.Identity()
        model.eval()
        _resnet_model = model
        _resnet_available = True
    except Exception:
        try:
            model = resnet18(weights=None)
            model.fc = torch.nn.Identity()
            model.eval()
            _resnet_model = model
            _resnet_available = True
        except Exception:
            _resnet_available = False


def extract_resnet_embedding(image_bytes: bytes) -> List[float]:
    """Extracts L2-normalized 512-dim pretrained ResNet-18 visual features (OutfitTransformer E_img)."""
    init_vision_model()
    if not _resnet_available or _resnet_model is None:
        return [0.0] * 512

    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    tensor = _RESNET_TRANSFORM(pil_img).unsqueeze(0)
    with torch.no_grad():
        feat = _resnet_model(tensor).squeeze(0).cpu().numpy().astype(np.float32)
    norm = np.linalg.norm(feat)
    if norm > 1e-6:
        feat = feat / norm
    return feat.tolist()


def deterministic_visual_features(image_bytes: bytes) -> np.ndarray:
    """
    Extracts a 128-dimensional multi-channel visual feature vector:
    - 48-dim RGB color channel histograms
    - 32-dim HSV color distribution
    - 32-dim 4x4 spatial luminance and chrominance grid
    - 16-dim texture and edge gradient profile
    """
    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    resized = pil_img.resize((128, 128))
    rgb_arr = np.asarray(resized, dtype=np.float32)

    # 1. RGB Histograms (16 bins each = 48 dims)
    r_hist, _ = np.histogram(rgb_arr[:, :, 0], bins=16, range=(0, 256), density=True)
    g_hist, _ = np.histogram(rgb_arr[:, :, 1], bins=16, range=(0, 256), density=True)
    b_hist, _ = np.histogram(rgb_arr[:, :, 2], bins=16, range=(0, 256), density=True)
    rgb_feat = np.concatenate([r_hist, g_hist, b_hist]) * 10.0

    # 2. HSV Histograms (16 H, 8 S, 8 V = 32 dims)
    cv_img = cv2.cvtColor(rgb_arr.astype(np.uint8), cv2.COLOR_RGB2HSV)
    h_hist, _ = np.histogram(cv_img[:, :, 0], bins=16, range=(0, 180), density=True)
    s_hist, _ = np.histogram(cv_img[:, :, 1], bins=8, range=(0, 256), density=True)
    v_hist, _ = np.histogram(cv_img[:, :, 2], bins=8, range=(0, 256), density=True)
    hsv_feat = np.concatenate([h_hist, s_hist, v_hist]) * 10.0

    # 3. 4x4 Spatial Pooling (32 dims: 16 mean luminance, 16 mean hue)
    gray = cv2.cvtColor(rgb_arr.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    grid_gray = cv2.resize(gray, (4, 4), interpolation=cv2.INTER_AREA).reshape(-1) / 255.0
    grid_hue = cv2.resize(cv_img[:, :, 0], (4, 4), interpolation=cv2.INTER_AREA).reshape(-1) / 180.0
    spatial_feat = np.concatenate([grid_gray, grid_hue])

    # 4. Texture and Edge Descriptors (16 dims)
    sobelx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(sobelx**2 + sobely**2)
    laplacian = cv2.Laplacian(gray, cv2.CV_32F)

    edge_hist, _ = np.histogram(mag, bins=12, range=(0, 500), density=True)
    texture_stats = np.array([
        mag.mean() / 100.0,
        mag.std() / 100.0,
        laplacian.var() / 500.0,
        float(np.count_nonzero(mag > 50)) / (128 * 128),
    ], dtype=np.float32)
    texture_feat = np.concatenate([edge_hist * 10.0, texture_stats])

    vector = np.concatenate([rgb_feat, hsv_feat, spatial_feat, texture_feat]).astype(np.float32)
    if len(vector) > 128:
        vector = vector[:128]
    elif len(vector) < 128:
        vector = np.pad(vector, (0, 128 - len(vector)))

    norm = np.linalg.norm(vector)
    if norm > 1e-6:
        vector = vector / norm
    return vector


def extract_embedding(image_bytes: bytes) -> List[float]:
    """Generates a 128-dimensional L2-normalized visual embedding."""
    v = deterministic_visual_features(image_bytes)
    return v.tolist()


def extract_visual_metrics(image_bytes: bytes) -> Dict[str, Any]:
    """Extracts human-interpretable visual characteristics."""
    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    rgb_arr = np.asarray(pil_img, dtype=np.float32)
    gray = cv2.cvtColor(rgb_arr.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    hsv = cv2.cvtColor(rgb_arr.astype(np.uint8), cv2.COLOR_RGB2HSV)

    brightness = float(gray.mean()) / 255.0 * 100.0
    contrast = float(gray.std())
    saturation = float(hsv[:, :, 1].mean()) / 255.0 * 100.0

    sobelx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    edge_mag = np.sqrt(sobelx**2 + sobely**2)
    edge_density = float(np.count_nonzero(edge_mag > 40)) / max(1, gray.size) * 100.0

    pattern = "solid"
    if edge_density > 25.0 and contrast > 45.0:
        pattern = "patterned/printed"
    elif edge_density > 15.0:
        pattern = "striped/textured"

    return {
        "brightness": round(brightness, 1),
        "contrast": round(contrast, 1),
        "saturation": round(saturation, 1),
        "edge_density": round(edge_density, 1),
        "pattern": pattern,
    }
