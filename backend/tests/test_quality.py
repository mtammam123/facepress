"""FacePress — Unit Test F1.3: Face Quality Assessment."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from backend.app.cv.config import QualityConfig
from backend.app.cv.exceptions import InvalidImageError
from backend.app.cv.interface import Detection
from backend.app.cv.quality import (
    ERR_EXTREME_POSE,
    ERR_FACE_OUT_OF_BOUNDS,
    ERR_FACE_TOO_SMALL,
    ERR_IMAGE_BLURRY,
    ERR_INVALID_LANDMARKS,
    ERR_MISSING_LANDMARKS,
    ERR_MULTIPLE_FACES,
    ERR_NO_FACE,
    ERR_TOO_BRIGHT,
    ERR_TOO_DARK,
    FaceQualityChecker,
)


def _frontal_landmarks(cx: float = 300.0, cy: float = 200.0) -> np.ndarray:
    return np.array(
        [
            [cx - 40.0, cy - 30.0],
            [cx + 40.0, cy - 30.0],
            [cx, cy + 15.0],
            [cx - 35.0, cy + 55.0],
            [cx + 35.0, cy + 55.0],
        ],
        dtype=np.float32,
    )


def test_acceptable_face_passes_all_checks(sample_image: np.ndarray, sample_detection: Detection) -> None:
    checker = FaceQualityChecker()
    result = checker.check([sample_detection], image=sample_image)
    assert result.is_acceptable is True
    assert result.error_code is None
    assert result.face_count == 1
    assert result.blur_score is not None and result.blur_score > 40.0
    assert result.brightness_score is not None and 50.0 <= result.brightness_score <= 200.0


def test_no_face_rejected(sample_image: np.ndarray) -> None:
    result = FaceQualityChecker().check([], image=sample_image)
    assert not result.is_acceptable
    assert result.error_code == ERR_NO_FACE
    assert result.face_count == 0


def test_low_confidence_filtered_as_no_face(sample_image: np.ndarray, sample_detection: Detection) -> None:
    low_det = Detection(bbox=sample_detection.bbox, confidence=0.3, landmarks=sample_detection.landmarks)
    result = FaceQualityChecker().check([low_det], image=sample_image)
    assert not result.is_acceptable
    assert result.error_code == ERR_NO_FACE


def test_multiple_faces_rejected(sample_image: np.ndarray, sample_detection: Detection) -> None:
    det2 = Detection(bbox=(420.0, 100.0, 560.0, 260.0), confidence=0.9, landmarks=_frontal_landmarks(490.0, 180.0))
    result = FaceQualityChecker().check([sample_detection, det2], image=sample_image)
    assert not result.is_acceptable
    assert result.error_code == ERR_MULTIPLE_FACES
    assert result.face_count == 2


def test_face_too_small_rejected(sample_image: np.ndarray) -> None:
    det = Detection(
        bbox=(250.0, 150.0, 310.0, 210.0),  # 60x60 < 112
        confidence=0.9,
        landmarks=np.array(
            [[268, 170], [292, 170], [280, 185], [270, 198], [290, 198]],
            dtype=np.float32,
        ),
    )
    result = FaceQualityChecker().check([det], image=sample_image)
    assert not result.is_acceptable
    assert ERR_FACE_TOO_SMALL in result.error_codes


def test_blurry_image_rejected(sample_image: np.ndarray, sample_detection: Detection) -> None:
    blurry = cv2.GaussianBlur(sample_image, (31, 31), sigmaX=15)
    result = FaceQualityChecker().check([sample_detection], image=blurry)
    assert not result.is_acceptable
    assert ERR_IMAGE_BLURRY in result.error_codes
    assert result.blur_score is not None and result.blur_score < 40.0


def test_too_dark_image_rejected(sample_detection: Detection) -> None:
    dark = np.full((480, 640, 3), 15, dtype=np.uint8)
    result = FaceQualityChecker().check([sample_detection], image=dark)
    assert not result.is_acceptable
    assert ERR_TOO_DARK in result.error_codes


def test_too_bright_image_rejected(sample_detection: Detection) -> None:
    bright = np.full((480, 640, 3), 245, dtype=np.uint8)
    result = FaceQualityChecker().check([sample_detection], image=bright)
    assert not result.is_acceptable
    assert ERR_TOO_BRIGHT in result.error_codes


def test_face_out_of_bounds_rejected(sample_image: np.ndarray) -> None:
    det = Detection(
        bbox=(0.0, 100.0, 180.0, 300.0),  # x1 menyentuh tepi kiri
        confidence=0.95,
        landmarks=_frontal_landmarks(90.0, 200.0),
    )
    result = FaceQualityChecker().check([det], image=sample_image)
    assert not result.is_acceptable
    assert ERR_FACE_OUT_OF_BOUNDS in result.error_codes


def test_missing_landmarks_rejected(sample_image: np.ndarray, sample_detection: Detection) -> None:
    det = Detection(bbox=sample_detection.bbox, confidence=0.95, landmarks=None)
    result = FaceQualityChecker().check([det], image=sample_image)
    assert not result.is_acceptable
    assert ERR_MISSING_LANDMARKS in result.error_codes


def test_invalid_landmarks_swapped_eyes_rejected(sample_image: np.ndarray, sample_detection: Detection) -> None:
    bad_lm = sample_detection.landmarks.copy()
    bad_lm[[0, 1]] = bad_lm[[1, 0]]  # tukar mata kiri dan kanan
    det = Detection(bbox=sample_detection.bbox, confidence=0.95, landmarks=bad_lm)
    result = FaceQualityChecker().check([det], image=sample_image)
    assert not result.is_acceptable
    assert ERR_INVALID_LANDMARKS in result.error_codes


def test_extreme_yaw_pose_rejected(sample_image: np.ndarray, sample_detection: Detection) -> None:
    bad_lm = sample_detection.landmarks.copy()
    bad_lm[2, 0] = bad_lm[0, 0] + 2.0  # hidung sangat dekat ke mata kiri
    det = Detection(bbox=sample_detection.bbox, confidence=0.95, landmarks=bad_lm)
    result = FaceQualityChecker().check([det], image=sample_image)
    assert not result.is_acceptable
    assert ERR_EXTREME_POSE in result.error_codes


def test_check_requires_image_or_shape(sample_detection: Detection) -> None:
    with pytest.raises(InvalidImageError):
        FaceQualityChecker().check([sample_detection])


def test_shape_only_check_runs_geometric_rules() -> None:
    checker = FaceQualityChecker(QualityConfig(min_face_size=100))
    det = Detection(
        bbox=(200.0, 100.0, 400.0, 300.0),
        confidence=0.95,
        landmarks=_frontal_landmarks(300.0, 200.0),
    )
    result = checker.check([det], image_shape=(480, 640))
    assert result.is_acceptable is True
    assert result.blur_score is None
    assert result.brightness_score is None
