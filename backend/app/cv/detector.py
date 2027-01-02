"""FacePress — SCRFD Face Detector (F1.2).

Implementasi deteksi wajah menggunakan model SCRFD-500M_KPS (`det_500m.onnx`)
melalui ONNX Runtime. Mendukung decoding multi-stride FPN anchor-distance
sesuai spesifikasi resmi InsightFace SCRFD (6, 9, 10, atau 15 output tensor),
NMS berbasis IoU, serta pemetaan koordinat bounding box dan 5 landmark kembali
ke ukuran gambar asli.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Sequence
from pathlib import Path

import cv2
import numpy as np

from .config import DetectorConfig
from .exceptions import ModelValidationError
from .interface import Detection, DetectorInterface
from .model_utils import LoadedModelInfo, load_onnx_session, validate_bgr_image

logger = logging.getLogger(__name__)


def letterbox_image(
    image: np.ndarray,
    input_size: tuple[int, int] = (640, 640),
    pad_value: int = 0,
) -> tuple[np.ndarray, float, tuple[int, int]]:
    """Resize gambar mempertahankan aspect ratio dengan zero-padding top-left.

    Pola ini sesuai dengan ``SCRFD._detect_candidates`` pada InsightFace
    sehingga output deteksi dapat dibandingkan langsung dengan referensi resmi.

    Args:
        image: Gambar BGR shape (H, W, 3).
        input_size: Target ukuran ``(width, height)``.
        pad_value: Nilai piksel padding (default 0 untuk SCRFD).

    Returns:
        Tuple ``(canvas, scale, (pad_x, pad_y))`` dengan ``pad_x=0, pad_y=0``.
    """
    validate_bgr_image(image)
    orig_h, orig_w = image.shape[:2]
    target_w, target_h = int(input_size[0]), int(input_size[1])
    if target_w <= 0 or target_h <= 0:
        raise ValueError(f"input_size harus positif, diterima {input_size}.")

    im_ratio = float(orig_h) / float(orig_w)
    model_ratio = float(target_h) / float(target_w)
    if im_ratio > model_ratio:
        new_h = target_h
        new_w = max(1, int(new_h / im_ratio))
    else:
        new_w = target_w
        new_h = max(1, int(new_w * im_ratio))

    scale = float(new_h) / float(orig_h)
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    canvas = np.full((target_h, target_w, 3), pad_value, dtype=np.uint8)
    canvas[:new_h, :new_w, :] = resized
    return canvas, scale, (0, 0)


def distance2bbox(
    points: np.ndarray,
    distance: np.ndarray,
    max_shape: tuple[int, int] | None = None,
) -> np.ndarray:
    """Decode jarak (left, top, right, bottom) terhadap anchor center ke ``[x1, y1, x2, y2]``."""
    x1 = points[:, 0] - distance[:, 0]
    y1 = points[:, 1] - distance[:, 1]
    x2 = points[:, 0] + distance[:, 2]
    y2 = points[:, 1] + distance[:, 3]
    if max_shape is not None:
        max_h, max_w = max_shape[:2]
        x1 = np.clip(x1, 0, max_w)
        y1 = np.clip(y1, 0, max_h)
        x2 = np.clip(x2, 0, max_w)
        y2 = np.clip(y2, 0, max_h)
    return np.stack([x1, y1, x2, y2], axis=-1)


def distance2kps(
    points: np.ndarray,
    distance: np.ndarray,
    max_shape: tuple[int, int] | None = None,
) -> np.ndarray:
    """Decode offset 5 landmark (10 nilai) terhadap anchor center."""
    preds = []
    for i in range(0, distance.shape[1], 2):
        px = points[:, 0] + distance[:, i]
        py = points[:, 1] + distance[:, i + 1]
        if max_shape is not None:
            max_h, max_w = max_shape[:2]
            px = np.clip(px, 0, max_w)
            py = np.clip(py, 0, max_h)
        preds.append(px)
        preds.append(py)
    return np.stack(preds, axis=-1)


def nms_boxes(
    boxes: np.ndarray,
    scores: np.ndarray,
    iou_threshold: float = 0.40,
    score_threshold: float = 0.0,
) -> list[int]:
    """Non-Maximum Suppression (greedy IoU) untuk box format ``[x1, y1, x2, y2]``.

    Menggunakan definisi area ``(x2 - x1 + 1) * (y2 - y1 + 1)`` agar konsisten
    dengan implementasi referensi SCRFD pada InsightFace.
    """
    if len(boxes) == 0 or len(scores) == 0:
        return []

    boxes_arr = np.asarray(boxes, dtype=np.float32)
    scores_arr = np.asarray(scores, dtype=np.float32).reshape(-1)

    valid_idx = np.where(scores_arr >= score_threshold)[0]
    if valid_idx.size == 0:
        return []

    x1 = boxes_arr[:, 0]
    y1 = boxes_arr[:, 1]
    x2 = boxes_arr[:, 2]
    y2 = boxes_arr[:, 3]
    areas = (x2 - x1 + 1.0) * (y2 - y1 + 1.0)

    order: np.ndarray = np.asarray(
        valid_idx[np.argsort(-scores_arr[valid_idx], kind="stable")], dtype=np.intp
    )
    keep: list[int] = []

    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        if order.size == 1:
            break

        rest = order[1:]
        xx1 = np.maximum(x1[i], x1[rest])
        yy1 = np.maximum(y1[i], y1[rest])
        xx2 = np.minimum(x2[i], x2[rest])
        yy2 = np.minimum(y2[i], y2[rest])

        w = np.maximum(0.0, xx2 - xx1 + 1.0)
        h = np.maximum(0.0, yy2 - yy1 + 1.0)
        inter = w * h
        denom = areas[i] + areas[rest] - inter
        ovr = np.where(denom > 0.0, inter / denom, 0.0)

        inds = np.where(ovr <= iou_threshold)[0]
        order = rest[inds]

    return keep


class SCRFDDetector(DetectorInterface):
    """Face detector SCRFD-500M_KPS berbasis ONNX Runtime."""

    def __init__(
        self,
        model_path: str | Path,
        config: DetectorConfig | None = None,
        providers: Sequence[str] | None = None,
        expected_sha256: str | None = None,
    ) -> None:
        self.config = config or DetectorConfig()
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

        if not self._model_info.inputs:
            raise ModelValidationError("Model SCRFD tidak memiliki input tensor.")
        self.input_name = self._model_info.inputs[0].name
        self.output_names = [o.name for o in self._model_info.outputs]

        input_shape = self._model_info.inputs[0].shape
        if len(input_shape) != 4:
            raise ModelValidationError(
                f"Input SCRFD harus NCHW rank 4, diterima shape {input_shape}."
            )
        in_c, in_h_spec, in_w_spec = input_shape[1], input_shape[2], input_shape[3]
        if isinstance(in_c, int) and in_c != 3:
            raise ModelValidationError(f"Channel input SCRFD harus 3 (RGB), diterima {in_c}.")
        cfg_w, cfg_h = self.config.input_size
        if isinstance(in_h_spec, int) and in_h_spec != cfg_h:
            raise ModelValidationError(
                f"Tinggi input statis model SCRFD ({in_h_spec}) tidak cocok dengan konfigurasi ({cfg_h})."
            )
        if isinstance(in_w_spec, int) and in_w_spec != cfg_w:
            raise ModelValidationError(
                f"Lebar input statis model SCRFD ({in_w_spec}) tidak cocok dengan konfigurasi ({cfg_w})."
            )

        if not self._model_info.outputs:
            raise ModelValidationError("Model SCRFD tidak memiliki output tensor.")
        self._batched = len(self._model_info.outputs[0].shape) == 3
        output_count = len(self.output_names)
        self._feat_stride_fpn: tuple[int, ...]
        if output_count == 6:
            self._fmc = 3
            self._feat_stride_fpn = (8, 16, 32)
            self._num_anchors = 2
            self._use_kps = False
        elif output_count == 9:
            self._fmc = 3
            self._feat_stride_fpn = (8, 16, 32)
            self._num_anchors = 2
            self._use_kps = True
        elif output_count == 10:
            self._fmc = 5
            self._feat_stride_fpn = (8, 16, 32, 64, 128)
            self._num_anchors = 1
            self._use_kps = False
        elif output_count == 15:
            self._fmc = 5
            self._feat_stride_fpn = (8, 16, 32, 64, 128)
            self._num_anchors = 1
            self._use_kps = True
        else:
            raise ModelValidationError(
                f"Jumlah output SCRFD tidak didukung: {output_count} (harus 6, 9, 10, atau 15)."
            )

        max_stride = max(self._feat_stride_fpn)
        if cfg_w % max_stride != 0 or cfg_h % max_stride != 0:
            raise ModelValidationError(
                f"input_size {self.config.input_size} harus kelipatan stride maksimum {max_stride} "
                f"untuk varian SCRFD {output_count}-output."
            )

        # Validasi jumlah anchor jika dimensi output statis.
        for idx, stride in enumerate(self._feat_stride_fpn):
            expected_anchors = (cfg_h // stride) * (cfg_w // stride) * self._num_anchors
            out_shape = self._model_info.outputs[idx].shape
            anchor_axis = 1 if self._batched else 0
            if len(out_shape) > anchor_axis and isinstance(out_shape[anchor_axis], int):
                if out_shape[anchor_axis] != expected_anchors:
                    raise ModelValidationError(
                        f"Dimensi output SCRFD indeks {idx} memiliki {out_shape[anchor_axis]} anchor, "
                        f"diharapkan {expected_anchors} untuk input_size {self.config.input_size} (stride {stride})."
                    )

        self._center_cache: dict[tuple[int, int, int], np.ndarray] = {}
        self._lock = threading.Lock()
        self._is_warmed = False

    @property
    def model_info(self) -> LoadedModelInfo:
        """Metadata validasi dan provider aktif model detector."""
        return self._model_info

    @property
    def uses_keypoints(self) -> bool:
        """True jika graph model mengeluarkan 5 facial landmarks."""
        return self._use_kps

    def warmup(self) -> None:
        """Jalankan dummy inference untuk inisialisasi buffer ONNX Runtime (thread-safe)."""
        with self._lock:
            in_w, in_h = self.config.input_size
            dummy = np.zeros((1, 3, in_h, in_w), dtype=np.float32)
            _ = self.session.run(self.output_names, {self.input_name: dummy})
            self._is_warmed = True
            logger.debug("SCRFD detector warmed up (%dx%d)", in_w, in_h)

    def _ensure_warmed(self) -> None:
        if not self._is_warmed:
            with self._lock:
                if not self._is_warmed:
                    in_w, in_h = self.config.input_size
                    dummy = np.zeros((1, 3, in_h, in_w), dtype=np.float32)
                    _ = self.session.run(self.output_names, {self.input_name: dummy})
                    self._is_warmed = True
                    logger.debug("SCRFD detector warmed up (%dx%d)", in_w, in_h)

    def _anchor_centers(self, feat_h: int, feat_w: int, stride: int) -> np.ndarray:
        key = (feat_h, feat_w, stride)
        with self._lock:
            cached = self._center_cache.get(key)
            if cached is not None:
                return cached

        grid_y, grid_x = np.mgrid[:feat_h, :feat_w]
        grid = np.stack((grid_x, grid_y), axis=-1).astype(np.float32)
        centers = (grid * stride).reshape((-1, 2))
        if self._num_anchors > 1:
            centers = np.stack([centers] * self._num_anchors, axis=1).reshape((-1, 2))
        with self._lock:
            if len(self._center_cache) < 64:
                self._center_cache[key] = centers
        return centers

    def _preprocess(self, image: np.ndarray) -> tuple[np.ndarray, float, tuple[int, int]]:
        """Letterbox gambar dan bentuk tensor NCHW float32 RGB."""
        canvas, scale, pad = letterbox_image(
            image,
            input_size=self.config.input_size,
            pad_value=self.config.letterbox_pad_value,
        )
        in_w, in_h = self.config.input_size
        blob = cv2.dnn.blobFromImage(
            canvas,
            1.0 / self.config.input_std,
            (in_w, in_h),
            (self.config.input_mean, self.config.input_mean, self.config.input_mean),
            swapRB=True,
        )
        return np.ascontiguousarray(blob, dtype=np.float32), scale, pad

    def _postprocess(
        self,
        outputs: Sequence[np.ndarray],
        scale: float,
        pad: tuple[int, int],
        orig_shape: tuple[int, int],
        input_hw: tuple[int, int],
    ) -> list[Detection]:
        """Decode multi-stride output SCRFD ke koordinat gambar asli lalu terapkan NMS."""
        input_h, input_w = input_hw
        fmc = self._fmc
        threshold = self.config.score_threshold

        scores_list: list[np.ndarray] = []
        bboxes_list: list[np.ndarray] = []
        kpss_list: list[np.ndarray] = []

        for idx, stride in enumerate(self._feat_stride_fpn):
            if self._batched:
                scores = np.asarray(outputs[idx][0], dtype=np.float32)
                bbox_preds = np.asarray(outputs[idx + fmc][0], dtype=np.float32) * stride
                kps_preds = (
                    np.asarray(outputs[idx + fmc * 2][0], dtype=np.float32) * stride
                    if self._use_kps
                    else None
                )
            else:
                scores = np.asarray(outputs[idx], dtype=np.float32)
                bbox_preds = np.asarray(outputs[idx + fmc], dtype=np.float32) * stride
                kps_preds = (
                    np.asarray(outputs[idx + fmc * 2], dtype=np.float32) * stride
                    if self._use_kps
                    else None
                )

            feat_h = input_h // stride
            feat_w = input_w // stride
            centers = self._anchor_centers(feat_h, feat_w, stride)

            if scores.ndim == 1:
                scores_flat = scores
                scores_col = scores[:, None]
            else:
                scores_flat = scores[:, 0]
                scores_col = scores

            pos_inds = np.where(scores_flat >= threshold)[0]
            if pos_inds.size == 0:
                continue

            pos_centers = centers[pos_inds]
            pos_bboxes = distance2bbox(pos_centers, bbox_preds[pos_inds])
            scores_list.append(scores_col[pos_inds])
            bboxes_list.append(pos_bboxes)

            if self._use_kps and kps_preds is not None:
                pos_kpss = distance2kps(pos_centers, kps_preds[pos_inds]).reshape((-1, 5, 2))
                kpss_list.append(pos_kpss)

        if not scores_list:
            return []

        all_scores = np.vstack(scores_list).reshape(-1)
        all_bboxes = np.vstack(bboxes_list).astype(np.float32, copy=False)
        all_kpss = (
            np.vstack(kpss_list).astype(np.float32, copy=False)
            if self._use_kps and kpss_list
            else None
        )

        pad_x, pad_y = pad
        orig_h, orig_w = orig_shape[:2]
        all_bboxes[:, [0, 2]] = (all_bboxes[:, [0, 2]] - pad_x) / scale
        all_bboxes[:, [1, 3]] = (all_bboxes[:, [1, 3]] - pad_y) / scale
        if all_kpss is not None:
            all_kpss[:, :, 0] = (all_kpss[:, :, 0] - pad_x) / scale
            all_kpss[:, :, 1] = (all_kpss[:, :, 1] - pad_y) / scale

        keep = nms_boxes(
            all_bboxes,
            all_scores,
            iou_threshold=self.config.nms_iou_threshold,
            score_threshold=threshold,
        )
        if self.config.max_detections > 0:
            keep = keep[: self.config.max_detections]

        detections: list[Detection] = []
        for idx in keep:
            x1, y1, x2, y2 = all_bboxes[idx]
            x1 = float(np.clip(x1, 0.0, float(orig_w)))
            y1 = float(np.clip(y1, 0.0, float(orig_h)))
            x2 = float(np.clip(x2, 0.0, float(orig_w)))
            y2 = float(np.clip(y2, 0.0, float(orig_h)))
            if x2 <= x1 or y2 <= y1:
                continue

            lm: np.ndarray | None = None
            if all_kpss is not None:
                lm = all_kpss[idx].copy()
                lm[:, 0] = np.clip(lm[:, 0], 0.0, float(orig_w))
                lm[:, 1] = np.clip(lm[:, 1], 0.0, float(orig_h))

            detections.append(
                Detection(
                    bbox=(x1, y1, x2, y2),
                    confidence=float(all_scores[idx]),
                    landmarks=lm,
                )
            )

        return detections

    def detect(self, image: np.ndarray) -> list[Detection]:
        """Deteksi wajah dalam gambar BGR dan kembalikan koordinat pada gambar asli."""
        validate_bgr_image(image)
        self._ensure_warmed()

        orig_h, orig_w = image.shape[:2]
        blob, scale, pad = self._preprocess(image)
        outputs = self.session.run(self.output_names, {self.input_name: blob})
        input_hw = (int(blob.shape[2]), int(blob.shape[3]))
        return self._postprocess(outputs, scale, pad, (orig_h, orig_w), input_hw)
