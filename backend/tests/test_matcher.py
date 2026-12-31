"""FacePress — Unit Test F1.5: Face Matcher (1:1 & 1:N with margin)."""

from __future__ import annotations

import numpy as np
import pytest

from backend.app.cv.config import MatcherConfig
from backend.app.cv.exceptions import EmbeddingDimensionError
from backend.app.cv.interface import FaceEmbedding, GalleryEntry
from backend.app.cv.matcher import FaceMatcher, cosine_similarity


def _make_emb(values: list[float], model_id: str = "mobilefacenet_webface600k") -> FaceEmbedding:
    arr = np.array(values, dtype=np.float32)
    norm = np.linalg.norm(arr)
    if norm > 0:
        arr = arr / norm
    return FaceEmbedding(embedding=arr, normalized=True, model_id=model_id)


def test_cosine_similarity_identities() -> None:
    a = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    b = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    c = np.array([-1.0, 0.0, 0.0], dtype=np.float32)
    assert abs(cosine_similarity(a, a) - 1.0) < 1e-6
    assert abs(cosine_similarity(a, b) - 0.0) < 1e-6
    assert abs(cosine_similarity(a, c) - (-1.0)) < 1e-6


def test_cosine_similarity_zero_vector_returns_zero() -> None:
    a = np.array([0.0, 0.0], dtype=np.float32)
    b = np.array([1.0, 0.0], dtype=np.float32)
    assert cosine_similarity(a, b) == 0.0


def test_cosine_similarity_dimension_mismatch_raises() -> None:
    with pytest.raises(EmbeddingDimensionError):
        cosine_similarity(np.ones(3), np.ones(4))


def test_match_threshold_boundary() -> None:
    matcher = FaceMatcher(MatcherConfig(threshold=0.80, margin=0.05))
    q = _make_emb([1.0, 0.0])
    exact = _make_emb([0.8, 0.6])  # cosine = 0.8
    below = _make_emb([0.79, 0.613])  # cosine ~ 0.79
    assert matcher.match_single(q, exact).is_match is True
    assert matcher.match_single(q, below).is_match is False


def test_identify_matched_with_margin() -> None:
    matcher = FaceMatcher(MatcherConfig(threshold=0.40, margin=0.05))
    q = _make_emb([1.0, 0.0])
    gallery = [
        GalleryEntry("ID-A", (_make_emb([0.95, 0.312]), _make_emb([0.5, 0.866]))),  # max ~0.95
        GalleryEntry("ID-B", (_make_emb([0.6, 0.8]),)),  # ~0.60
    ]
    res = matcher.identify(q, gallery)
    assert res.is_match is True
    assert res.status == "MATCHED"
    assert res.identity_id == "ID-A"
    assert res.second_best_similarity is not None
    assert res.margin is not None and res.margin >= 0.05
    assert res.calibrated is False


def test_identify_rejected_when_margin_too_small() -> None:
    matcher = FaceMatcher(MatcherConfig(threshold=0.40, margin=0.10))
    q = _make_emb([1.0, 0.0])
    gallery = [
        GalleryEntry("ID-A", (_make_emb([0.80, 0.60]),)),  # 0.80
        GalleryEntry("ID-B", (_make_emb([0.75, 0.661]),)),  # ~0.75 (margin ~0.05 < 0.10)
    ]
    res = matcher.identify(q, gallery)
    assert res.is_match is False
    assert res.status == "UNKNOWN_FACE"
    assert res.identity_id is None  # Tidak membocorkan kandidat!


def test_identify_single_entry_skips_margin() -> None:
    matcher = FaceMatcher(MatcherConfig(threshold=0.40, margin=0.20))
    q = _make_emb([1.0, 0.0])
    gallery = [GalleryEntry("ID-ONLY", (_make_emb([0.6, 0.8]),))]
    res = matcher.identify(q, gallery)
    assert res.is_match is True
    assert res.identity_id == "ID-ONLY"
    assert res.second_best_similarity is None
    assert res.margin is None


def test_identify_unknown_face_below_threshold() -> None:
    matcher = FaceMatcher(MatcherConfig(threshold=0.40, margin=0.05))
    q = _make_emb([1.0, 0.0])
    gallery = [GalleryEntry("ID-A", (_make_emb([0.1, 0.995]),))]
    res = matcher.identify(q, gallery)
    assert res.status == "UNKNOWN_FACE"
    assert res.identity_id is None


def test_identify_empty_gallery() -> None:
    matcher = FaceMatcher(MatcherConfig(threshold=0.40, margin=0.05))
    res = matcher.identify(_make_emb([1.0, 0.0]), [])
    assert res.status == "EMPTY_GALLERY"
    assert res.identity_id is None


def test_identify_rejects_mismatched_model_id() -> None:
    matcher = FaceMatcher(MatcherConfig(model_id="mobilefacenet_webface600k"))
    q = _make_emb([1.0, 0.0], model_id="w600k_r50")
    with pytest.raises(ValueError):
        matcher.identify(q, [GalleryEntry("ID-A", (_make_emb([1.0, 0.0]),))])
