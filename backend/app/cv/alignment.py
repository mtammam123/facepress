"""FacePress — Face Alignment (F1.4).

Implementasi alignment wajah 5 titik menggunakan transformasi similarity
ke template standar ArcFace 112x112 agar selaras dengan ``norm_crop``
pada InsightFace.
"""

from __future__ import annotations

import logging
from typing import Optional, Tuple

import cv2
import numpy as np
from skimage import transform as trans

from .config import AlignmentConfig
from .exceptions import AlignmentError
from .interface import Detection
from .model_utils import validate_bgr_image

logger = logging.getLogger(__name__)

# Referensi landmark standar ArcFace untuk ukuran 112x112
# Urutan: mata kiri-img, mata kanan-img, hidung, mulut kiri-img, mulut kanan-img
REFERENCE_LANDMARKS = np.array(
    [
        [38.2946, 51.6963],
        [73.5318, 51.5014],
        [56.0252, 71.7366],
        [41.5493, 92.3655],
        [70.7299, 92.2041],
    ],
    dtype=np.float32,
)


def estimate_similarity_matrix(
    landmarks: np.ndarray,
    output_size: Tuple[int, int] = (112, 112),
) -> np.ndarray:
    """Hitung matriks similarity transform 2x3 dari 5 landmark ke template ArcFace."""
    lm_arr = np.asarray(landmarks, dtype=np.float32)
    if lm_arr.shape != (5, 2) or not np.all(np.isfinite(lm_arr)):
        raise AlignmentError("Landmarks harus berbentuk (5, 2) dan bernilai finite.")

    out_w, out_h = int(output_size[0]), int(output_size[1])
    if out_w <= 0 or out_h <= 0:
        raise AlignmentError(f"output_size harus positif, diterima {output_size}.")

    dst = REFERENCE_LANDMARKS.copy()
    dst[:, 0] *= float(out_w) / 112.0
    dst[:, 1] *= float(out_h) / 112.0

    # Gunakan scikit-image SimilarityTransform agar selaras dengan InsightFace face_align.
    if hasattr(trans.SimilarityTransform, "from_estimate"):
        tform = trans.SimilarityTransform.from_estimate(lm_arr, dst)
        if tform is None:
            raise AlignmentError("Gagal mengestimasi similarity transform (titik degenerate).")
        matrix = np.asarray(tform.params[:2, :], dtype=np.float64)
    else:
        tform = trans.SimilarityTransform()
        ok = tform.estimate(lm_arr, dst)
        if not ok:
            raise AlignmentError("Gagal mengestimasi similarity transform (titik degenerate).")
        matrix = np.asarray(tform.params[:2, :], dtype=np.float64)

    if not np.all(np.isfinite(matrix)):
        raise AlignmentError("Matriks transform hasil estimasi tidak finite.")
    return matrix


class FaceAligner:
    """Aligner wajah berbasis similarity transform 5 landmarks."""

    def __init__(
        self,
        output_size: Optional[Tuple[int, int]] = None,
        config: Optional[AlignmentConfig] = None,
    ) -> None:
        base = config or AlignmentConfig()
        if output_size is not None:
            self.config = AlignmentConfig(
                output_size=output_size,
                border_value=base.border_value,
                allow_bbox_fallback=base.allow_bbox_fallback,
            )
        else:
            self.config = base
        self.output_size = self.config.output_size

    def align(self, image: np.ndarray, detection: Detection) -> Optional[np.ndarray]:
        """Align wajah dari gambar asli menggunakan 5 landmarks.

        Args:
            image: Gambar BGR shape (H, W, 3).
            detection: Detection dengan landmarks (5, 2).

        Returns:
            Gambar wajah ter-align BGR shape ``(H_out, W_out, 3)``, atau ``None``
            jika gagal dan ``allow_bbox_fallback=True``.
        """
        validate_bgr_image(image)
        if detection.landmarks is None:
            if self.config.allow_bbox_fallback:
                logger.warning(
                    "Landmarks tidak tersedia; menggunakan fallback crop bounding box."
                )
                return self._crop_fallback(image, detection)
            raise AlignmentError("Facial landmarks wajib tersedia untuk alignment wajah.")

        matrix = estimate_similarity_matrix(detection.landmarks, self.output_size)
        return cv2.warpAffine(
            image,
            matrix,
            self.output_size,
            borderValue=self.config.border_value,
        )

    def _crop_fallback(
        self, image: np.ndarray, detection: Detection
    ) -> Optional[np.ndarray]:
        """Fallback crop bounding box ketika alignment eksplisit diizinkan."""
        x1, y1, x2, y2 = (int(v) for v in detection.bbox)
        img_h, img_w = image.shape[:2]
        x1 = max(0, x1)
        y1 = max(0, y1)
        x2 = min(img_w, x2)
        y2 = min(img_h, y2)
        if x2 <= x1 or y2 <= y1:
            return None
        cropped = image[y1:y2, x1:x2]
        return cv2.resize(cropped, self.output_size, interpolation=cv2.INTER_LINEAR)
