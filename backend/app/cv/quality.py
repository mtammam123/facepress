"""FacePress — Face Quality Assessment (F1.3).

Validasi kualitas wajah sebelum alignment dan ekstraksi embedding:
1. Jumlah wajah (tepat satu wajah di atas ambang skor).
2. Ukuran wajah minimum (lebar dan tinggi bbox).
3. Ketajaman / blur (variansi Laplacian pada crop grayscale ukuran tetap).
4. Pencahayaan / kecerahan (rata-rata intensitas grayscale crop).
5. Posisi wajah (batas frame dan margin minimum dari tepi).
6. Kualitas landmark (keberadaan, finite, urutan mata, jarak antar mata,
   sudut roll, dan asimetri yaw sebagai indikasi pose frontal).
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field

import cv2
import numpy as np

from .config import QualityConfig
from .exceptions import InvalidImageError
from .interface import Detection
from .model_utils import validate_bgr_image

logger = logging.getLogger(__name__)


# Kode kesalahan terstruktur untuk konsumsi service/API pada fase berikutnya.
ERR_NO_FACE = "NO_FACE"
ERR_MULTIPLE_FACES = "MULTIPLE_FACES"
ERR_FACE_TOO_SMALL = "FACE_TOO_SMALL"
ERR_IMAGE_BLURRY = "IMAGE_BLURRY"
ERR_TOO_DARK = "TOO_DARK"
ERR_TOO_BRIGHT = "TOO_BRIGHT"
ERR_FACE_OUT_OF_BOUNDS = "FACE_OUT_OF_BOUNDS"
ERR_MISSING_LANDMARKS = "MISSING_LANDMARKS"
ERR_INVALID_LANDMARKS = "INVALID_LANDMARKS"
ERR_EXTREME_POSE = "EXTREME_POSE"

# Pemetaan sub-kode diagnostik modul CV ke kode error API kasar
# sesuai docs/API_SPECIFICATION.md dan docs/SRS.md.
QUALITY_ERROR_TO_API_CODE: dict[str, str] = {
    ERR_NO_FACE: "NO_FACE",
    ERR_MULTIPLE_FACES: "MULTIPLE_FACES",
    ERR_FACE_TOO_SMALL: "POOR_QUALITY",
    ERR_IMAGE_BLURRY: "POOR_QUALITY",
    ERR_TOO_DARK: "POOR_QUALITY",
    ERR_TOO_BRIGHT: "POOR_QUALITY",
    ERR_FACE_OUT_OF_BOUNDS: "POOR_QUALITY",
    ERR_MISSING_LANDMARKS: "POOR_QUALITY",
    ERR_INVALID_LANDMARKS: "POOR_QUALITY",
    ERR_EXTREME_POSE: "POOR_QUALITY",
}


@dataclass
class QualityResult:
    """Hasil pemeriksaan kualitas wajah lengkap dengan metrik diagnostik."""

    is_acceptable: bool
    reasons: list[str]
    face_count: int
    largest_face_bbox: tuple[float, float, float, float] | None = None
    blur_score: float | None = None
    brightness_score: float | None = None
    eye_distance_ratio: float | None = None
    eye_roll_degrees: float | None = None
    yaw_asymmetry_ratio: float | None = None
    error_codes: list[str] = field(default_factory=list)
    selected_detection: Detection | None = None

    @property
    def error_code(self) -> str | None:
        """Kode kesalahan utama (pertama) jika ditolak, atau None jika lolos."""
        return self.error_codes[0] if self.error_codes else None

    @property
    def api_error_code(self) -> str | None:
        """Kode error API terstandar (NO_FACE, MULTIPLE_FACES, atau POOR_QUALITY)."""
        primary = self.error_code
        if primary is None:
            return None
        return QUALITY_ERROR_TO_API_CODE.get(primary, "POOR_QUALITY")


class FaceQualityChecker:
    """Pemeriksa kualitas wajah dengan konfigurasi terpisah."""

    def __init__(self, config: QualityConfig | None = None) -> None:
        self.config = config or QualityConfig()

    def check(
        self,
        detections: list[Detection],
        image: np.ndarray | None = None,
        image_shape: tuple[int, int] | None = None,
    ) -> QualityResult:
        """Evaluasi kualitas wajah dari hasil deteksi dan gambar asli.

        Args:
            detections: Daftar Detection dari detector.
            image: Gambar BGR asli (H, W, 3). Wajib untuk cek blur & pencahayaan.
            image_shape: Fallback ``(height, width)`` bila ``image`` tidak diberikan.

        Returns:
            QualityResult dengan status penerimaan, kode error, alasan, dan metrik.

        Raises:
            InvalidImageError: Jika ``image`` maupun ``image_shape`` tidak diberikan
                atau format ``image`` tidak valid.
        """
        if image is not None:
            validate_bgr_image(image)
            img_h, img_w = image.shape[:2]
        elif image_shape is not None:
            img_h, img_w = int(image_shape[0]), int(image_shape[1])
            if img_h <= 0 or img_w <= 0:
                raise InvalidImageError(f"image_shape tidak valid: {image_shape}.")
        else:
            raise InvalidImageError("Harus menyediakan argumen 'image' atau 'image_shape'.")

        cfg = self.config
        valid_detections = [d for d in detections if d.confidence >= cfg.min_confidence]
        face_count = len(valid_detections)

        # 1. Jumlah wajah
        if face_count < cfg.min_face_count:
            return QualityResult(
                is_acceptable=False,
                reasons=["Tidak ada wajah terdeteksi di atas ambang skor"],
                face_count=face_count,
                error_codes=[ERR_NO_FACE],
            )
        if face_count > cfg.max_faces:
            return QualityResult(
                is_acceptable=False,
                reasons=[
                    f"Terlalu banyak wajah terdeteksi: {face_count} (maksimal {cfg.max_faces})"
                ],
                face_count=face_count,
                error_codes=[ERR_MULTIPLE_FACES],
            )

        selected = max(valid_detections, key=lambda d: d.confidence)
        x1, y1, x2, y2 = selected.bbox
        face_w = x2 - x1
        face_h = y2 - y1

        error_codes: list[str] = []
        reasons: list[str] = []

        # 2. Ukuran wajah
        if face_w < cfg.min_face_size or face_h < cfg.min_face_size:
            error_codes.append(ERR_FACE_TOO_SMALL)
            reasons.append(
                f"Wajah terlalu kecil: {face_w:.0f}x{face_h:.0f} px (min {cfg.min_face_size} px)"
            )

        # 3. Posisi wajah (margin dari tepi frame)
        if not self._check_position(selected.bbox, img_w, img_h):
            error_codes.append(ERR_FACE_OUT_OF_BOUNDS)
            reasons.append("Posisi wajah terlalu dekat dengan tepi frame atau terpotong")

        # 4. Kualitas landmark & estimasi pose sederhana
        eye_dist_ratio: float | None = None
        eye_roll_deg: float | None = None
        yaw_asym: float | None = None
        lm_codes, lm_reasons, lm_metrics = self._check_landmarks(selected, img_w, img_h)
        error_codes.extend(lm_codes)
        reasons.extend(lm_reasons)
        eye_dist_ratio, eye_roll_deg, yaw_asym = lm_metrics

        # 5 & 6. Blur dan pencahayaan (memerlukan citra asli)
        blur_score: float | None = None
        brightness_score: float | None = None
        if image is not None:
            crop = self._extract_crop(image, selected.bbox)
            if crop is None:
                if ERR_FACE_OUT_OF_BOUNDS not in error_codes:
                    error_codes.append(ERR_FACE_OUT_OF_BOUNDS)
                    reasons.append("Area crop wajah tidak valid atau kosong")
            else:
                gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
                blur_score = self._compute_blur(gray)
                brightness_score = float(np.mean(gray))

                if blur_score < cfg.min_blur_variance:
                    error_codes.append(ERR_IMAGE_BLURRY)
                    reasons.append(
                        f"Gambar wajah buram (Laplacian variance {blur_score:.1f} < {cfg.min_blur_variance:.1f})"
                    )

                if brightness_score < cfg.min_brightness:
                    error_codes.append(ERR_TOO_DARK)
                    reasons.append(
                        f"Pencahayaan terlalu gelap (kecerahan {brightness_score:.1f} < {cfg.min_brightness:.1f})"
                    )
                elif brightness_score > cfg.max_brightness:
                    error_codes.append(ERR_TOO_BRIGHT)
                    reasons.append(
                        f"Pencahayaan terlalu terang (kecerahan {brightness_score:.1f} > {cfg.max_brightness:.1f})"
                    )

        return QualityResult(
            is_acceptable=len(error_codes) == 0,
            reasons=reasons,
            face_count=face_count,
            largest_face_bbox=selected.bbox,
            blur_score=blur_score,
            brightness_score=brightness_score,
            eye_distance_ratio=eye_dist_ratio,
            eye_roll_degrees=eye_roll_deg,
            yaw_asymmetry_ratio=yaw_asym,
            error_codes=error_codes,
            selected_detection=selected,
        )

    def _check_position(
        self, bbox: tuple[float, float, float, float], img_w: int, img_h: int
    ) -> bool:
        x1, y1, x2, y2 = bbox
        margin_x = img_w * self.config.min_edge_margin_ratio
        margin_y = img_h * self.config.min_edge_margin_ratio
        if x2 <= x1 or y2 <= y1:
            return False
        if x1 < margin_x or y1 < margin_y:
            return False
        if x2 > (img_w - margin_x) or y2 > (img_h - margin_y):
            return False
        return True

    def _extract_crop(
        self, image: np.ndarray, bbox: tuple[float, float, float, float]
    ) -> np.ndarray | None:
        img_h, img_w = image.shape[:2]
        x1 = max(0, int(math.floor(bbox[0])))
        y1 = max(0, int(math.floor(bbox[1])))
        x2 = min(img_w, int(math.ceil(bbox[2])))
        y2 = min(img_h, int(math.ceil(bbox[3])))
        if x2 <= x1 or y2 <= y1:
            return None
        crop = image[y1:y2, x1:x2]
        return crop if crop.size > 0 else None

    def _compute_blur(self, gray_crop: np.ndarray) -> float:
        resized = cv2.resize(gray_crop, self.config.blur_eval_size, interpolation=cv2.INTER_LINEAR)
        laplacian = cv2.Laplacian(resized, cv2.CV_64F)
        return float(laplacian.var())

    def _check_landmarks(
        self, detection: Detection, img_w: int, img_h: int
    ) -> tuple[list[str], list[str], tuple[float | None, float | None, float | None]]:
        codes: list[str] = []
        reasons: list[str] = []
        cfg = self.config

        lm = detection.landmarks
        if lm is None:
            if cfg.require_landmarks:
                codes.append(ERR_MISSING_LANDMARKS)
                reasons.append("Facial landmarks tidak tersedia untuk validasi dan alignment")
            return codes, reasons, (None, None, None)

        lm_arr = np.asarray(lm, dtype=np.float32)
        if lm_arr.shape != (5, 2) or not np.all(np.isfinite(lm_arr)):
            codes.append(ERR_INVALID_LANDMARKS)
            reasons.append("Bentuk atau nilai facial landmarks tidak valid (bukan 5x2 finite)")
            return codes, reasons, (None, None, None)

        # Pastikan landmark berada di dalam batas frame
        if (
            np.any(lm_arr[:, 0] < 0)
            or np.any(lm_arr[:, 0] > img_w)
            or np.any(lm_arr[:, 1] < 0)
            or np.any(lm_arr[:, 1] > img_h)
        ):
            codes.append(ERR_INVALID_LANDMARKS)
            reasons.append("Koordinat facial landmarks berada di luar batas gambar")
            return codes, reasons, (None, None, None)

        # Urutan SCRFD/ArcFace: [eye_left_img, eye_right_img, nose, mouth_left_img, mouth_right_img]
        left_eye, right_eye, nose, left_mouth, right_mouth = lm_arr
        face_w = max(1e-6, detection.bbox[2] - detection.bbox[0])

        # Mata kiri di citra harus berada di sebelah kiri mata kanan di citra
        if right_eye[0] <= left_eye[0]:
            codes.append(ERR_INVALID_LANDMARKS)
            reasons.append("Urutan landmark mata tidak valid (terbalik atau bertumpuk)")
            return codes, reasons, (None, None, None)

        # Hidung secara vertikal umumnya berada di antara garis mata dan garis mulut
        eye_center_y = 0.5 * (left_eye[1] + right_eye[1])
        mouth_center_y = 0.5 * (left_mouth[1] + right_mouth[1])
        if not (eye_center_y < nose[1] < mouth_center_y):
            codes.append(ERR_INVALID_LANDMARKS)
            reasons.append("Susunan vertikal landmark mata-hidung-mulut tidak valid")
            return codes, reasons, (None, None, None)

        eye_dx = float(right_eye[0] - left_eye[0])
        eye_dy = float(right_eye[1] - left_eye[1])
        eye_dist = math.hypot(eye_dx, eye_dy)
        eye_dist_ratio = eye_dist / face_w
        eye_roll_deg = abs(math.degrees(math.atan2(eye_dy, eye_dx)))

        eye_vec = right_eye - left_eye
        eye_unit = eye_vec / max(1e-6, eye_dist)
        eye_mid = 0.5 * (left_eye + right_eye)
        # Proyeksi hidung pada sumbu kedua mata (invarian terhadap kemiringan/roll).
        # 0.0 = simetris frontal; 1.0 = hidung sejajar salah satu mata.
        nose_offset_along_eyes = float(np.dot(nose - eye_mid, eye_unit))
        yaw_asym = abs(nose_offset_along_eyes) / max(1e-6, 0.5 * eye_dist)

        if eye_dist_ratio < cfg.min_eye_distance_ratio:
            codes.append(ERR_INVALID_LANDMARKS)
            reasons.append(
                f"Jarak antar mata terlalu kecil terhadap lebar wajah ({eye_dist_ratio:.2f} < {cfg.min_eye_distance_ratio:.2f})"
            )

        if eye_roll_deg > cfg.max_eye_roll_degrees:
            codes.append(ERR_EXTREME_POSE)
            reasons.append(
                f"Kemiringan kepala (roll) terlalu besar ({eye_roll_deg:.1f}° > {cfg.max_eye_roll_degrees:.1f}°)"
            )

        if yaw_asym > cfg.max_yaw_asymmetry_ratio:
            codes.append(ERR_EXTREME_POSE)
            reasons.append(
                f"Pose wajah tidak cukup frontal (asimetri yaw {yaw_asym:.2f} > {cfg.max_yaw_asymmetry_ratio:.2f})"
            )

        return codes, reasons, (eye_dist_ratio, eye_roll_deg, yaw_asym)
