"""FacePress — Unit Test F1.2: SCRFD Detector Utilities & Decode."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from app.cv.config import DetectorConfig
from app.cv.detector import (
    SCRFDDetector,
    distance2bbox,
    distance2kps,
    letterbox_image,
    nms_boxes,
)
from app.cv.exceptions import (
    InvalidImageError,
    ModelHashMismatchError,
    ModelNotFoundError,
    ModelValidationError,
)
from app.cv.model_utils import LoadedModelInfo, ModelIOSpec


def test_letterbox_preserves_aspect_ratio_landscape() -> None:
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    canvas, scale, pad = letterbox_image(image, (640, 640))
    assert canvas.shape == (640, 640, 3)
    assert abs(scale - 3.2) < 1e-6
    assert pad == (0, 0)


def test_letterbox_preserves_aspect_ratio_portrait() -> None:
    image = np.zeros((400, 200, 3), dtype=np.uint8)
    canvas, scale, pad = letterbox_image(image, (640, 640))
    assert canvas.shape == (640, 640, 3)
    assert abs(scale - 1.6) < 1e-6
    assert pad == (0, 0)


def test_letterbox_rejects_invalid_image() -> None:
    with pytest.raises(InvalidImageError):
        letterbox_image(np.zeros((100, 100), dtype=np.uint8))


def test_distance2bbox_decode() -> None:
    points = np.array([[100.0, 200.0]], dtype=np.float32)
    distances = np.array([[10.0, 20.0, 30.0, 40.0]], dtype=np.float32)
    boxes = distance2bbox(points, distances)
    np.testing.assert_allclose(boxes, [[90.0, 180.0, 130.0, 240.0]])


def test_distance2kps_decode() -> None:
    points = np.array([[100.0, 100.0]], dtype=np.float32)
    deltas = np.array([[-10, -5, 10, -5, 0, 5, -8, 15, 8, 15]], dtype=np.float32)
    kps = distance2kps(points, deltas).reshape(1, 5, 2)
    expected = np.array(
        [[[90, 95], [110, 95], [100, 105], [92, 115], [108, 115]]], dtype=np.float32
    )
    np.testing.assert_allclose(kps, expected)


def test_nms_empty() -> None:
    assert nms_boxes(np.zeros((0, 4)), np.zeros((0,))) == []


def test_nms_suppresses_overlapping_and_keeps_disjoint() -> None:
    boxes = np.array(
        [
            [10, 10, 110, 110],  # high score
            [12, 12, 112, 112],  # heavy overlap with box 0
            [300, 300, 400, 400],  # disjoint
        ],
        dtype=np.float32,
    )
    scores = np.array([0.92, 0.70, 0.85], dtype=np.float32)
    keep = nms_boxes(boxes, scores, iou_threshold=0.4)
    assert keep == [0, 2]


def test_detector_raises_on_missing_model() -> None:
    with pytest.raises(ModelNotFoundError):
        SCRFDDetector(model_path="models/nonexistent_scrfd.onnx")


def _fake_model_info(
    input_shape: tuple[object, ...],
    output_shapes: list[tuple[object, ...]],
) -> LoadedModelInfo:
    return LoadedModelInfo(
        path=Path("fake_det.onnx"),
        size_bytes=123,
        sha256="a" * 64,
        active_providers=("CPUExecutionProvider",),
        requested_providers=("CPUExecutionProvider",),
        inputs=(ModelIOSpec(name="input.1", shape=input_shape, type="tensor(float)"),),
        outputs=tuple(
            ModelIOSpec(name=f"out_{i}", shape=s, type="tensor(float)")
            for i, s in enumerate(output_shapes)
        ),
    )


def _scrfd_9_outputs(h: int | str = 640, w: int | str = 640) -> list[tuple[object, ...]]:
    if isinstance(h, int) and isinstance(w, int):
        a = [(h // s) * (w // s) * 2 for s in (8, 16, 32)]
    else:
        a = ["n0", "n1", "n2"]  # type: ignore[list-item]
    return [
        (a[0], 1),
        (a[1], 1),
        (a[2], 1),
        (a[0], 4),
        (a[1], 4),
        (a[2], 4),
        (a[0], 10),
        (a[1], 10),
        (a[2], 10),
    ]


@pytest.mark.parametrize(
    ("input_shape", "output_shapes", "input_size", "match"),
    [
        ((1, 3, 640), _scrfd_9_outputs(), (640, 640), "NCHW rank 4"),
        ((1, 1, 640, 640), _scrfd_9_outputs(), (640, 640), "Channel input"),
        ((1, 3, 320, 640), _scrfd_9_outputs(), (640, 640), "Tinggi input statis"),
        ((1, 3, 640, 320), _scrfd_9_outputs(), (640, 640), "Lebar input statis"),
        ((1, 3, "?", "?"), [(10, 1)] * 5, (640, 640), "Jumlah output SCRFD"),
        ((1, 3, "?", "?"), [("n", 1)] * 10, (608, 608), "kelipatan stride maksimum 128"),
        ((1, 3, 640, 640), _scrfd_9_outputs(320, 320), (640, 640), "anchor"),
    ],
)
def test_detector_rejects_invalid_onnx_io_specs(
    input_shape: tuple[object, ...],
    output_shapes: list[tuple[object, ...]],
    input_size: tuple[int, int],
    match: str,
) -> None:
    fake_session = MagicMock()
    info = _fake_model_info(input_shape, output_shapes)
    with (
        patch("app.cv.detector.load_onnx_session", return_value=(fake_session, info)),
        pytest.raises(ModelValidationError, match=match),
    ):
        SCRFDDetector(
            model_path="fake_det.onnx",
            config=DetectorConfig(input_size=input_size, require_hash=False, expected_sha256=None),
        )


def test_detector_accepts_dynamic_onnx_input_and_warms_once() -> None:
    fake_session = MagicMock()
    fake_session.run.return_value = [
        np.zeros((1, 1), dtype=np.float32),
        np.zeros((1, 1), dtype=np.float32),
        np.zeros((1, 1), dtype=np.float32),
        np.zeros((1, 4), dtype=np.float32),
        np.zeros((1, 4), dtype=np.float32),
        np.zeros((1, 4), dtype=np.float32),
        np.zeros((1, 10), dtype=np.float32),
        np.zeros((1, 10), dtype=np.float32),
        np.zeros((1, 10), dtype=np.float32),
    ]
    info = _fake_model_info((1, 3, "?", "?"), _scrfd_9_outputs(640, 640))
    with patch("app.cv.detector.load_onnx_session", return_value=(fake_session, info)):
        det = SCRFDDetector(
            model_path="fake_det.onnx",
            config=DetectorConfig(input_size=(640, 640), require_hash=False, expected_sha256=None),
        )
        det._ensure_warmed()
        det._ensure_warmed()
        assert fake_session.run.call_count == 1


def test_detector_rejects_mismatched_sha256(tmp_path: Path) -> None:
    fake = tmp_path / "det.onnx"
    fake.write_bytes(b"not-the-real-model")
    with pytest.raises(ModelHashMismatchError):
        SCRFDDetector(model_path=fake, config=DetectorConfig(expected_sha256="0" * 64))


def test_detector_rejects_missing_hash_when_required(tmp_path: Path) -> None:
    fake = tmp_path / "det.onnx"
    fake.write_bytes(b"not-the-real-model")
    with pytest.raises(ModelValidationError, match="expected_sha256"):
        SCRFDDetector(
            model_path=fake,
            config=DetectorConfig(expected_sha256=None, require_hash=True),
        )
