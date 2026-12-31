"""FacePress — Unit Test F1.2: SCRFD Detector Utilities & Decode."""

from __future__ import annotations

import numpy as np
import pytest

from backend.app.cv.detector import (
    SCRFDDetector,
    distance2bbox,
    distance2kps,
    letterbox_image,
    nms_boxes,
)
from backend.app.cv.exceptions import InvalidImageError, ModelNotFoundError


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
            [10, 10, 110, 110],   # high score
            [12, 12, 112, 112],   # heavy overlap with box 0
            [300, 300, 400, 400], # disjoint
        ],
        dtype=np.float32,
    )
    scores = np.array([0.92, 0.70, 0.85], dtype=np.float32)
    keep = nms_boxes(boxes, scores, iou_threshold=0.4)
    assert keep == [0, 2]


def test_detector_raises_on_missing_model() -> None:
    with pytest.raises(ModelNotFoundError):
        SCRFDDetector(model_path="backend/models/nonexistent_scrfd.onnx")
