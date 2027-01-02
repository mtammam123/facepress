"""FacePress — Unit Test F1.1: Model Interface, Validation & SHA-256 Verification."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pytest

from app.cv.config import (
    MOBILEFACENET_SPEC,
    MOBILEFACENET_WEBFACE600K_SHA256,
    SCRFD_500M_KPS_SHA256,
    SCRFD_500M_SPEC,
    DetectorConfig,
    MatcherConfig,
    RecognizerConfig,
)
from app.cv.exceptions import (
    ModelHashMismatchError,
    ModelLoadError,
    ModelNotFoundError,
    ModelValidationError,
)
from app.cv.interface import Detection, FaceEmbedding, MatchResult
from app.cv.model_utils import compute_sha256, load_onnx_session, validate_model_file


def test_detection_dataclass() -> None:
    lm = np.zeros((5, 2), dtype=np.float32)
    det = Detection(bbox=(10.0, 20.0, 110.0, 120.0), confidence=0.9, landmarks=lm)
    assert det.bbox == (10.0, 20.0, 110.0, 120.0)
    assert det.confidence == 0.9
    assert det.landmarks is not None
    assert det.landmarks.shape == (5, 2)


def test_face_embedding_dataclass() -> None:
    emb = np.zeros(512, dtype=np.float32)
    fe = FaceEmbedding(embedding=emb, normalized=True)
    assert fe.embedding.shape == (512,)
    assert fe.normalized is True
    assert fe.model_id == "mobilefacenet_webface600k"


def test_match_result_dataclass() -> None:
    mr = MatchResult(is_match=True, similarity=0.85, threshold=0.40, identity_id="ID-01")
    assert mr.is_match is True
    assert mr.identity_id == "ID-01"


def test_compute_sha256_known_value(tmp_path: Path) -> None:
    content = b"FacePress model integrity test"
    model_file = tmp_path / "sample.onnx"
    model_file.write_bytes(content)
    assert compute_sha256(model_file) == hashlib.sha256(content).hexdigest()


def test_validate_model_missing_raises(tmp_path: Path) -> None:
    with pytest.raises(ModelNotFoundError):
        validate_model_file(tmp_path / "does_not_exist.onnx")


def test_validate_model_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(ModelValidationError):
        validate_model_file(tmp_path)


def test_validate_model_wrong_extension_raises(tmp_path: Path) -> None:
    bad_file = tmp_path / "weights.pt"
    bad_file.write_bytes(b"fake")
    with pytest.raises(ModelValidationError):
        validate_model_file(bad_file)


def test_validate_model_empty_file_raises(tmp_path: Path) -> None:
    empty = tmp_path / "empty.onnx"
    empty.write_bytes(b"")
    with pytest.raises(ModelValidationError):
        validate_model_file(empty)


def test_validate_model_bad_sha256_format_raises(tmp_path: Path) -> None:
    f = tmp_path / "dummy.onnx"
    f.write_bytes(b"abc")
    with pytest.raises(ModelValidationError):
        validate_model_file(f, expected_sha256="not-a-valid-hash")


def test_validate_model_hash_mismatch_raises(tmp_path: Path) -> None:
    f = tmp_path / "dummy.onnx"
    f.write_bytes(b"abc")
    with pytest.raises(ModelHashMismatchError):
        validate_model_file(f, expected_sha256="0" * 64)


def test_load_corrupted_onnx_raises_model_load_error(tmp_path: Path) -> None:
    f = tmp_path / "corrupt.onnx"
    f.write_bytes(b"not valid protobuf onnx bytes")
    with pytest.raises(ModelLoadError):
        load_onnx_session(f)


def test_matcher_config_defaults_marked_uncalibrated() -> None:
    cfg = MatcherConfig()
    assert cfg.metric == "cosine"
    assert cfg.calibrated is False
    assert cfg.threshold == 0.40
    assert cfg.margin == 0.05


def test_matcher_config_invalid_values() -> None:
    with pytest.raises(ValueError):
        MatcherConfig(metric="euclidean")
    with pytest.raises(ValueError):
        MatcherConfig(threshold=1.5)
    with pytest.raises(ValueError):
        MatcherConfig(margin=-0.1)


def test_model_specs_have_valid_sha256() -> None:
    for spec in (SCRFD_500M_SPEC, MOBILEFACENET_SPEC):
        assert len(spec.expected_sha256) == 64
        assert all(ch in "0123456789abcdef" for ch in spec.expected_sha256)


def test_validate_model_require_hash_missing_raises(tmp_path: Path) -> None:
    f = tmp_path / "dummy.onnx"
    f.write_bytes(b"abc")
    with pytest.raises(ModelValidationError, match="expected_sha256"):
        validate_model_file(f, expected_sha256=None, require_hash=True)


def test_validate_model_require_hash_matching_passes(tmp_path: Path) -> None:
    content = b"FacePress verified content"
    f = tmp_path / "dummy.onnx"
    f.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    path, size, actual = validate_model_file(f, expected_sha256=digest.upper(), require_hash=True)
    assert path == f.resolve()
    assert size == len(content)
    assert actual == digest


def test_default_configs_enforce_sha256_integrity() -> None:
    det_cfg = DetectorConfig()
    rec_cfg = RecognizerConfig()
    assert det_cfg.require_hash is True
    assert det_cfg.expected_sha256 == SCRFD_500M_KPS_SHA256
    assert rec_cfg.require_hash is True
    assert rec_cfg.expected_sha256 == MOBILEFACENET_WEBFACE600K_SHA256


@pytest.mark.parametrize(
    "kwargs",
    [
        {"input_size": (0, 640)},
        {"input_size": (640, -32)},
        {"input_size": (600, 600)},  # bukan kelipatan 32
        {"score_threshold": 0.0},
        {"score_threshold": 1.2},
        {"nms_iou_threshold": 0.0},
        {"max_detections": -1},
        {"input_std": 0.0},
    ],
)
def test_detector_config_rejects_invalid_values(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        DetectorConfig(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"input_size": (0, 112)},
        {"embedding_dim": 0},
        {"input_std": -1.0},
    ],
)
def test_recognizer_config_rejects_invalid_values(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        RecognizerConfig(**kwargs)  # type: ignore[arg-type]
