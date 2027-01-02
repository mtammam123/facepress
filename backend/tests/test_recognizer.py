"""FacePress — Unit Test F1.4 (Hardening): MobileFaceNet Recognizer Error Paths."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from app.cv.config import RecognizerConfig
from app.cv.exceptions import (
    EmbeddingDimensionError,
    InvalidImageError,
    ModelHashMismatchError,
    ModelValidationError,
)
from app.cv.model_utils import LoadedModelInfo, ModelIOSpec
from app.cv.recognizer import MobileFaceNetRecognizer, l2_normalize


def _fake_rec_info(
    input_shape: tuple[object, ...] = ("None", 3, 112, 112),
    output_shape: tuple[object, ...] = (1, 512),
) -> LoadedModelInfo:
    return LoadedModelInfo(
        path=Path("fake_rec.onnx"),
        size_bytes=123,
        sha256="b" * 64,
        active_providers=("CPUExecutionProvider",),
        requested_providers=("CPUExecutionProvider",),
        inputs=(ModelIOSpec(name="input.1", shape=input_shape, type="tensor(float)"),),
        outputs=(ModelIOSpec(name="516", shape=output_shape, type="tensor(float)"),),
    )


def _valid_embedding(seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    vec = rng.standard_normal((1, 512)).astype(np.float32)
    return vec


def _make_mock_recognizer(session: MagicMock) -> MobileFaceNetRecognizer:
    with patch("app.cv.recognizer.load_onnx_session", return_value=(session, _fake_rec_info())):
        return MobileFaceNetRecognizer(
            model_path="fake_rec.onnx",
            config=RecognizerConfig(require_hash=False, expected_sha256=None),
        )


def test_l2_normalize_valid_and_invalid() -> None:
    normed = l2_normalize(np.array([3.0, 4.0], dtype=np.float32))
    np.testing.assert_allclose(normed, [0.6, 0.8], atol=1e-6)

    with pytest.raises(ValueError, match="NaN atau Inf"):
        l2_normalize(np.array([1.0, np.nan], dtype=np.float32))
    with pytest.raises(ValueError, match="NaN atau Inf"):
        l2_normalize(np.array([np.inf, 0.0], dtype=np.float32))
    with pytest.raises(ValueError, match="norma nol"):
        l2_normalize(np.zeros(512, dtype=np.float32))


@pytest.mark.parametrize(
    ("input_shape", "output_shape", "exc_cls"),
    [
        ((1, 3, 112), (1, 512), ModelValidationError),
        ((1, 1, 112, 112), (1, 512), ModelValidationError),
        ((1, 3, 224, 224), (1, 512), ModelValidationError),
        ((1, 3, 112, 112), (1, 256), EmbeddingDimensionError),
    ],
)
def test_recognizer_rejects_invalid_model_io_specs(
    input_shape: tuple[object, ...],
    output_shape: tuple[object, ...],
    exc_cls: type[Exception],
) -> None:
    fake_session = MagicMock()
    info = _fake_rec_info(input_shape=input_shape, output_shape=output_shape)
    with (
        patch("app.cv.recognizer.load_onnx_session", return_value=(fake_session, info)),
        pytest.raises(exc_cls),
    ):
        MobileFaceNetRecognizer(
            model_path="fake_rec.onnx",
            config=RecognizerConfig(require_hash=False, expected_sha256=None),
        )


def test_recognizer_rejects_invalid_image_without_breaking_next_call() -> None:
    session = MagicMock()
    session.run.return_value = [_valid_embedding()]
    rec = _make_mock_recognizer(session)

    for bad in (
        np.zeros((112, 112), dtype=np.uint8),  # 2D grayscale
        np.zeros((1, 112, 112, 3), dtype=np.uint8),  # 4D batch
        np.zeros((112, 112, 4), dtype=np.uint8),  # 4-channel RGBA
        np.zeros((0, 0, 3), dtype=np.uint8),  # empty
    ):
        with pytest.raises(InvalidImageError):
            rec.extract(bad)

    assert session.run.call_count == 0
    emb = rec.extract(np.full((112, 112, 3), 128, dtype=np.uint8))
    assert emb.embedding.shape == (512,)
    assert emb.normalized is True


def test_recognizer_rejects_bad_runtime_outputs_and_recovers() -> None:
    session = MagicMock()
    nan_vec = _valid_embedding()
    nan_vec[0, 10] = np.nan
    zero_vec = np.zeros((1, 512), dtype=np.float32)
    wrong_dim = np.ones((1, 256), dtype=np.float32)
    good_vec = _valid_embedding(seed=99)

    rec = _make_mock_recognizer(session)
    rec.warmup()

    # 1. Wrong dimension
    session.run.return_value = [wrong_dim]
    with pytest.raises(EmbeddingDimensionError):
        rec.extract(np.full((112, 112, 3), 128, dtype=np.uint8))

    # 2. NaN embedding
    session.run.return_value = [nan_vec]
    with pytest.raises(ValueError, match="NaN atau Inf"):
        rec.extract(np.full((112, 112, 3), 128, dtype=np.uint8))

    # 3. Zero-norm embedding
    session.run.return_value = [zero_vec]
    with pytest.raises(ValueError, match="norma nol"):
        rec.extract(np.full((112, 112, 3), 128, dtype=np.uint8))

    # 4. Subsequent valid inference still works cleanly
    session.run.return_value = [good_vec]
    result = rec.extract(np.full((112, 112, 3), 128, dtype=np.uint8))
    assert result.embedding.shape == (512,)
    assert result.normalized is True
    assert abs(float(np.linalg.norm(result.embedding)) - 1.0) < 1e-5


def test_recognizer_rejects_hash_mismatch_and_missing_required_hash(tmp_path: Path) -> None:
    fake = tmp_path / "rec.onnx"
    fake.write_bytes(b"corrupted-or-wrong-model")
    with pytest.raises(ModelHashMismatchError):
        MobileFaceNetRecognizer(model_path=fake, config=RecognizerConfig(expected_sha256="0" * 64))
    with pytest.raises(ModelValidationError, match="expected_sha256"):
        MobileFaceNetRecognizer(
            model_path=fake,
            config=RecognizerConfig(expected_sha256=None, require_hash=True),
        )
