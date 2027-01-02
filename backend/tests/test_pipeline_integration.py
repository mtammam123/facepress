"""FacePress — Integration Test F1: Real ONNX Models vs InsightFace Reference.

Menguji pipeline nyata menggunakan model resmi ``det_500m.onnx`` dan
``w600k_mbf.onnx`` yang tersimpan lokal di ``backend/models/`` (tidak di-commit)
serta gambar sampel bawaan paket ``insightface`` (tidak di-commit ke repo).
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from app.cv.alignment import FaceAligner
from app.cv.config import (
    MOBILEFACENET_WEBFACE600K_SHA256,
    SCRFD_500M_KPS_SHA256,
    DetectorConfig,
    MatcherConfig,
    QualityConfig,
    RecognizerConfig,
)
from app.cv.detector import SCRFDDetector
from app.cv.interface import GalleryEntry
from app.cv.matcher import FaceMatcher, cosine_similarity
from app.cv.quality import ERR_MULTIPLE_FACES, FaceQualityChecker
from app.cv.recognizer import MobileFaceNetRecognizer

BACKEND_DIR = Path(__file__).resolve().parents[1]
MODELS_DIR = BACKEND_DIR / "models"
DET_MODEL_PATH = MODELS_DIR / "det_500m.onnx"
REC_MODEL_PATH = MODELS_DIR / "w600k_mbf.onnx"

requires_models = pytest.mark.skipif(
    not (DET_MODEL_PATH.is_file() and REC_MODEL_PATH.is_file()),
    reason="Model ONNX lokal (det_500m.onnx / w600k_mbf.onnx) tidak tersedia di backend/models/",
)


def _sample_img_path(name: str) -> Path:
    insightface = pytest.importorskip(
        "insightface", reason="Paket opsional insightface tidak terpasang"
    )
    return Path(insightface.__file__).parent / "data" / "images" / name


def _embed_on_canvas(face_img: np.ndarray, canvas_h: int = 480, canvas_w: int = 640) -> np.ndarray:
    """Tempatkan gambar wajah crop di tengah canvas netral untuk simulasi framing kamera."""
    canvas = np.full((canvas_h, canvas_w, 3), 128, dtype=np.uint8)
    scale = 2
    resized = cv2.resize(face_img, (face_img.shape[1] * scale, face_img.shape[0] * scale))
    rh, rw = resized.shape[:2]
    y0 = (canvas_h - rh) // 2
    x0 = (canvas_w - rw) // 2
    canvas[y0 : y0 + rh, x0 : x0 + rw] = resized
    return canvas


@pytest.fixture(scope="module")
def detector() -> SCRFDDetector:
    return SCRFDDetector(
        DET_MODEL_PATH,
        config=DetectorConfig(
            input_size=(640, 640),
            score_threshold=0.5,
            nms_iou_threshold=0.4,
            expected_sha256=SCRFD_500M_KPS_SHA256,
        ),
    )


@pytest.fixture(scope="module")
def recognizer() -> MobileFaceNetRecognizer:
    return MobileFaceNetRecognizer(
        REC_MODEL_PATH,
        config=RecognizerConfig(expected_sha256=MOBILEFACENET_WEBFACE600K_SHA256),
    )


@pytest.mark.integration
@requires_models
def test_models_load_with_verified_sha256(
    detector: SCRFDDetector, recognizer: MobileFaceNetRecognizer
) -> None:
    assert detector.sha256 == SCRFD_500M_KPS_SHA256
    assert detector.uses_keypoints is True
    assert "CPUExecutionProvider" in detector.model_info.active_providers

    assert recognizer.sha256 == MOBILEFACENET_WEBFACE600K_SHA256
    assert recognizer.embedding_dim == 512
    assert "CPUExecutionProvider" in recognizer.model_info.active_providers


@pytest.mark.integration
@pytest.mark.reference
@requires_models
def test_detector_matches_insightface_reference_multi_face(detector: SCRFDDetector) -> None:
    pytest.importorskip("insightface", reason="Paket opsional insightface tidak terpasang")
    from insightface.model_zoo.scrfd import SCRFD

    img = cv2.imread(str(_sample_img_path("t1.jpg")))
    assert img is not None

    ours = detector.detect(img)
    ref_det = SCRFD(str(DET_MODEL_PATH), session=detector.session)
    ref_det.prepare(-1, det_thresh=0.5, nms_thresh=0.4, input_size=(640, 640))
    ref_bboxes, ref_kpss = ref_det.detect(img, input_size=(640, 640))

    assert len(ours) == ref_bboxes.shape[0] == 6
    for i, det in enumerate(ours):
        np.testing.assert_allclose(det.bbox, ref_bboxes[i, :4], atol=1e-2)
        assert abs(det.confidence - float(ref_bboxes[i, 4])) < 1e-4
        assert det.landmarks is not None and det.landmarks.shape == (5, 2)
        np.testing.assert_allclose(det.landmarks, ref_kpss[i], atol=1e-2)


@pytest.mark.integration
@pytest.mark.reference
@requires_models
def test_detector_single_face_on_canvas_and_quality_passes(detector: SCRFDDetector) -> None:
    raw_face = cv2.imread(str(_sample_img_path("Tom_Hanks_54745.png")))
    assert raw_face is not None
    canvas = _embed_on_canvas(raw_face)

    dets = detector.detect(canvas)
    assert len(dets) == 1

    quality = FaceQualityChecker(QualityConfig(min_face_size=100)).check(dets, image=canvas)
    assert quality.is_acceptable is True
    assert quality.face_count == 1
    assert quality.blur_score is not None
    assert quality.brightness_score is not None


@pytest.mark.integration
@pytest.mark.reference
@requires_models
def test_detector_and_quality_on_multi_face_image(detector: SCRFDDetector) -> None:
    img = cv2.imread(str(_sample_img_path("t1.jpg")))
    assert img is not None

    detections = detector.detect(img)
    assert len(detections) == 6

    quality = FaceQualityChecker(QualityConfig(max_faces=1)).check(detections, image=img)
    assert quality.is_acceptable is False
    assert quality.error_code == ERR_MULTIPLE_FACES


@pytest.mark.integration
@pytest.mark.reference
@requires_models
def test_recognizer_matches_insightface_reference_and_l2_normalized(
    detector: SCRFDDetector, recognizer: MobileFaceNetRecognizer
) -> None:
    pytest.importorskip("insightface", reason="Paket opsional insightface tidak terpasang")
    from insightface.model_zoo.arcface_onnx import ArcFaceONNX
    from insightface.utils import face_align

    raw_face = cv2.imread(str(_sample_img_path("Tom_Hanks_54745.png")))
    assert raw_face is not None
    canvas = _embed_on_canvas(raw_face)

    dets = detector.detect(canvas)
    assert len(dets) == 1

    aligned = FaceAligner().align(canvas, dets[0])
    assert aligned is not None and aligned.shape == (112, 112, 3)

    emb = recognizer.extract(aligned)
    assert emb.embedding.shape == (512,)
    assert emb.normalized is True
    assert abs(float(np.linalg.norm(emb.embedding)) - 1.0) < 1e-5

    # Bandingkan langsung dengan ArcFaceONNX resmi InsightFace
    ref_rec = ArcFaceONNX(str(REC_MODEL_PATH), session=recognizer.session)
    ref_aligned = face_align.norm_crop(canvas, dets[0].landmarks, image_size=112)
    ref_feat = ref_rec.get_feat(ref_aligned).flatten()
    ref_feat = ref_feat / np.linalg.norm(ref_feat)

    sim = cosine_similarity(emb.embedding, ref_feat)
    assert sim > 0.99999


@pytest.mark.integration
@pytest.mark.reference
@requires_models
def test_end_to_end_same_vs_different_identity(
    detector: SCRFDDetector, recognizer: MobileFaceNetRecognizer
) -> None:
    aligner = FaceAligner()
    matcher = FaceMatcher(MatcherConfig(threshold=0.40, margin=0.05))

    single_raw = cv2.imread(str(_sample_img_path("Tom_Hanks_54745.png")))
    group_img = cv2.imread(str(_sample_img_path("t1.jpg")))
    assert single_raw is not None and group_img is not None

    single_canvas = _embed_on_canvas(single_raw)
    single_det = detector.detect(single_canvas)[0]
    emb_single = recognizer.extract(aligner.align(single_canvas, single_det))

    # Flip horizontal sebagai simulasi sampel kedua identitas sama (self-consistency)
    flipped_canvas = cv2.flip(single_canvas, 1)
    flipped_det = detector.detect(flipped_canvas)[0]
    emb_flipped = recognizer.extract(aligner.align(flipped_canvas, flipped_det))

    # Wajah berbeda dari foto grup
    group_dets = detector.detect(group_img)
    other_emb = recognizer.extract(aligner.align(group_img, group_dets[0]))

    gallery = [
        GalleryEntry("SAMPLE-A", (emb_single,)),
        GalleryEntry("SAMPLE-B", (other_emb,)),
    ]

    same_res = matcher.identify(emb_flipped, gallery)
    assert same_res.is_match is True
    assert same_res.identity_id == "SAMPLE-A"
    assert same_res.best_similarity > 0.70

    # Uji identitas tidak terdaftar (wajah lain di foto grup)
    unknown_emb = recognizer.extract(aligner.align(group_img, group_dets[1]))
    unk_res = matcher.identify(unknown_emb, gallery)
    assert unk_res.status == "UNKNOWN_FACE"
    assert unk_res.identity_id is None
