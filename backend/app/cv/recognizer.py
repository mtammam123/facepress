"""FacePress — MobileFaceNet Recognizer (F1.4).

Implementasi ekstraksi embedding wajah menggunakan model MobileFaceNet@WebFace600K
(``w600k_mbf.onnx``) via ONNX Runtime.
Preprocessing: RGB, ``(x - 127.5) / 127.5``, NCHW float32.
Output: vektor embedding 512 dimensi, L2-normalized.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Sequence
from pathlib import Path

import cv2
import numpy as np

from .config import RecognizerConfig
from .exceptions import EmbeddingDimensionError, ModelValidationError
from .interface import FaceEmbedding, RecognizerInterface
from .model_utils import LoadedModelInfo, load_onnx_session, validate_bgr_image

logger = logging.getLogger(__name__)


def l2_normalize(vector: np.ndarray) -> np.ndarray:
    """Normalisasi L2 sebuah vektor 1D float32 dengan pemeriksaan finite & zero-norm."""
    arr = np.asarray(vector, dtype=np.float32).reshape(-1)
    if not np.all(np.isfinite(arr)):
        raise ValueError("Embedding mengandung nilai NaN atau Inf.")
    norm = float(np.linalg.norm(arr))
    if norm <= 0.0:
        raise ValueError("Embedding bernorma nol tidak dapat dinormalisasi.")
    return (arr / norm).astype(np.float32, copy=False)


class MobileFaceNetRecognizer(RecognizerInterface):
    """Face recognizer MobileFaceNet@WebFace600K berbasis ONNX Runtime."""

    def __init__(
        self,
        model_path: str | Path,
        config: RecognizerConfig | None = None,
        providers: Sequence[str] | None = None,
        expected_sha256: str | None = None,
    ) -> None:
        self.config = config or RecognizerConfig()
        resolved_providers = providers if providers is not None else self.config.providers
        resolved_sha256 = (
            expected_sha256 if expected_sha256 is not None else self.config.expected_sha256
        )

        self.session, self._model_info = load_onnx_session(
            model_path,
            expected_sha256=resolved_sha256,
            require_hash=self.config.require_hash,
            providers=resolved_providers,
        )
        self.model_path = self._model_info.path
        self.sha256 = self._model_info.sha256

        if not self._model_info.inputs or len(self._model_info.outputs) != 1:
            raise ModelValidationError(
                "Model recognizer harus memiliki minimal 1 input dan tepat 1 output."
            )

        in_spec = self._model_info.inputs[0]
        out_spec = self._model_info.outputs[0]
        self.input_name = in_spec.name
        self.output_names = [out_spec.name]

        if len(in_spec.shape) != 4:
            raise ModelValidationError(
                f"Input recognizer harus NCHW rank 4, diterima {in_spec.shape}."
            )
        in_c, in_h, in_w = in_spec.shape[1], in_spec.shape[2], in_spec.shape[3]
        if isinstance(in_c, int) and in_c != 3:
            raise ModelValidationError(f"Channel input recognizer harus 3 (RGB), diterima {in_c}.")
        cfg_w, cfg_h = self.config.input_size
        if (isinstance(in_h, int) and in_h != cfg_h) or (isinstance(in_w, int) and in_w != cfg_w):
            raise ModelValidationError(
                f"Ukuran input model {(in_w, in_h)} tidak cocok dengan konfigurasi {self.config.input_size}."
            )

        out_dim = out_spec.shape[-1]
        if isinstance(out_dim, int) and out_dim != self.config.embedding_dim:
            raise EmbeddingDimensionError(
                f"Dimensi output model {out_dim} tidak cocok dengan konfigurasi {self.config.embedding_dim}."
            )

        self._lock = threading.Lock()
        self._is_warmed = False

    @property
    def embedding_dim(self) -> int:
        """Dimensi embedding keluaran model (512 untuk MobileFaceNet)."""
        return self.config.embedding_dim

    @property
    def model_info(self) -> LoadedModelInfo:
        """Metadata validasi dan provider aktif model recognizer."""
        return self._model_info

    def warmup(self) -> None:
        """Jalankan dummy inference untuk inisialisasi buffer ONNX Runtime (thread-safe)."""
        with self._lock:
            in_w, in_h = self.config.input_size
            dummy = np.zeros((1, 3, in_h, in_w), dtype=np.float32)
            _ = self.session.run(self.output_names, {self.input_name: dummy})
            self._is_warmed = True
            logger.debug("MobileFaceNet recognizer warmed up (%dx%d)", in_w, in_h)

    def _ensure_warmed(self) -> None:
        if not self._is_warmed:
            with self._lock:
                if not self._is_warmed:
                    in_w, in_h = self.config.input_size
                    dummy = np.zeros((1, 3, in_h, in_w), dtype=np.float32)
                    _ = self.session.run(self.output_names, {self.input_name: dummy})
                    self._is_warmed = True
                    logger.debug("MobileFaceNet recognizer warmed up (%dx%d)", in_w, in_h)

    def _preprocess(self, aligned_face: np.ndarray) -> np.ndarray:
        """Preprocess citra wajah ter-align BGR ke tensor (1, 3, H, W) float32 RGB."""
        validate_bgr_image(aligned_face)
        in_w, in_h = self.config.input_size
        if aligned_face.shape[1] != in_w or aligned_face.shape[0] != in_h:
            aligned_face = cv2.resize(aligned_face, (in_w, in_h), interpolation=cv2.INTER_LINEAR)
        blob = cv2.dnn.blobFromImage(
            aligned_face,
            1.0 / self.config.input_std,
            (in_w, in_h),
            (self.config.input_mean, self.config.input_mean, self.config.input_mean),
            swapRB=True,
        )
        return np.ascontiguousarray(blob, dtype=np.float32)

    def extract(self, aligned_face: np.ndarray) -> FaceEmbedding:
        """Ekstraksi satu embedding wajah 512-d ter-normalisasi L2."""
        blob = self._preprocess(aligned_face)
        self._ensure_warmed()
        output = self.session.run(self.output_names, {self.input_name: blob})[0]
        raw = np.asarray(output, dtype=np.float32).reshape(-1)
        if raw.shape[0] != self.config.embedding_dim:
            raise EmbeddingDimensionError(
                f"Dimensi embedding aktual {raw.shape[0]}, diharapkan {self.config.embedding_dim}."
            )

        if self.config.normalize_output:
            vec = l2_normalize(raw)
            normalized = True
        else:
            vec = raw
            normalized = False

        return FaceEmbedding(
            embedding=vec,
            normalized=normalized,
            model_id=self.config.model_id,
        )

    def extract_batch(self, aligned_faces: Sequence[np.ndarray]) -> list[FaceEmbedding]:
        """Ekstraksi embedding untuk beberapa wajah ter-align secara berurutan.

        Catatan: Metadata output ``w600k_mbf.onnx`` mendeklarasikan shape ``[1, 512]``
        meskipun batch input dinamis, sehingga eksekusi aman dilakukan per sampel.
        """
        return [self.extract(face) for face in aligned_faces]
