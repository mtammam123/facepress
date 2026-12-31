"""FacePress — Pytest configuration (F1)."""

from pathlib import Path

import numpy as np
import pytest

from backend.app.cv.interface import Detection

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "backend" / "models"
DET_MODEL_PATH = MODELS_DIR / "det_500m.onnx"
REC_MODEL_PATH = MODELS_DIR / "w600k_mbf.onnx"


@pytest.fixture
def sample_image() -> np.ndarray:
    """Citra sintetis BGR tajam dengan pencahayaan sedang untuk unit test."""
    img = np.full((480, 640, 3), 128, dtype=np.uint8)
    # Tambahkan tekstur checkerboard tajam di area wajah sintetis
    for y in range(100, 300, 8):
        for x in range(200, 400, 8):
            if ((x // 8) + (y // 8)) % 2 == 0:
                img[y : y + 8, x : x + 8] = 190
            else:
                img[y : y + 8, x : x + 8] = 70
    return img


@pytest.fixture
def sample_detection() -> Detection:
    """Detection sintetis dengan 5 landmark wajah frontal valid."""
    return Detection(
        bbox=(200.0, 100.0, 400.0, 300.0),
        confidence=0.95,
        landmarks=np.array(
            [
                [260.0, 170.0],  # mata kiri-img
                [340.0, 170.0],  # mata kanan-img
                [300.0, 215.0],  # hidung
                [265.0, 255.0],  # mulut kiri-img
                [335.0, 255.0],  # mulut kanan-img
            ],
            dtype=np.float32,
        ),
    )
