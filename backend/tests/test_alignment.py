"""FacePress — Unit Test F1.4: Face Alignment."""

from __future__ import annotations

import numpy as np
import pytest

from app.cv.alignment import FaceAligner, estimate_similarity_matrix
from app.cv.config import AlignmentConfig
from app.cv.exceptions import AlignmentError
from app.cv.interface import Detection


def _make_image(h: int = 240, w: int = 320) -> np.ndarray:
    rng = np.random.default_rng(42)
    return rng.integers(0, 255, size=(h, w, 3), dtype=np.uint8)


def _sample_det() -> Detection:
    lm = np.array(
        [
            [110.0, 95.0],
            [170.0, 95.0],
            [140.0, 125.0],
            [115.0, 155.0],
            [165.0, 155.0],
        ],
        dtype=np.float32,
    )
    return Detection(bbox=(90.0, 60.0, 190.0, 185.0), confidence=0.95, landmarks=lm)


def test_aligner_output_size() -> None:
    aligner = FaceAligner(output_size=(112, 112))
    aligned = aligner.align(_make_image(), _sample_det())
    assert aligned is not None
    assert aligned.shape == (112, 112, 3)


@pytest.mark.reference
def test_aligner_matches_insightface_norm_crop() -> None:
    pytest.importorskip("insightface", reason="Paket opsional insightface tidak terpasang")
    from insightface.utils import face_align

    image = _make_image()
    det = _sample_det()
    ours = FaceAligner(output_size=(112, 112)).align(image, det)
    ref = face_align.norm_crop(image, det.landmarks, image_size=112)
    assert ours is not None
    np.testing.assert_array_equal(ours, ref)


def test_aligner_no_landmarks_raises_by_default() -> None:
    det = Detection(bbox=(50.0, 50.0, 150.0, 150.0), confidence=0.9, landmarks=None)
    with pytest.raises(AlignmentError):
        FaceAligner().align(_make_image(), det)


def test_aligner_no_landmarks_fallback_when_enabled() -> None:
    cfg = AlignmentConfig(output_size=(112, 112), allow_bbox_fallback=True)
    det = Detection(bbox=(50.0, 50.0, 150.0, 150.0), confidence=0.9, landmarks=None)
    aligned = FaceAligner(config=cfg).align(_make_image(), det)
    assert aligned is not None
    assert aligned.shape == (112, 112, 3)


def test_aligner_invalid_bbox_fallback_returns_none() -> None:
    cfg = AlignmentConfig(allow_bbox_fallback=True)
    det = Detection(bbox=(-10.0, -10.0, -5.0, -5.0), confidence=0.9, landmarks=None)
    assert FaceAligner(config=cfg).align(_make_image(), det) is None


def test_estimate_similarity_rejects_bad_landmarks() -> None:
    with pytest.raises(AlignmentError):
        estimate_similarity_matrix(np.zeros((4, 2), dtype=np.float32))
    with pytest.raises(AlignmentError):
        estimate_similarity_matrix(np.full((5, 2), np.nan, dtype=np.float32))
