"""FacePress — Computer Vision Configuration (F1).

Konfigurasi terpisah untuk parameter model dan threshold evaluasi/pencocokan.
Semua nilai threshold awal adalah nilai SEMENTARA (belum dikalibrasi pada
dataset evaluasi resmi FacePress) dan ditandai dengan ``calibrated=False``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Nilai awal sementara sesuai docs/COMPUTER_VISION_DESIGN.md bagian 3.
# WAJIB dikalibrasi ulang pada fase evaluasi (F8.2) menggunakan kurva ROC
# dan metrik FAR/FRR/FPIR/FNIR dari dataset resmi berpersetujuan.
PROVISIONAL_MATCH_THRESHOLD: float = 0.40
PROVISIONAL_MATCH_MARGIN: float = 0.05

# SHA-256 terverifikasi dari rilis resmi InsightFace Model Zoo (buffalo_sc.zip)
# Arsip buffalo_sc.zip SHA-256: 57d31b56b6ffa911c8a73cfc1707c73cab76efe7f13b675a05223bf42de47c72
SCRFD_500M_KPS_SHA256: str = "5e4447f50245bbd7966bd6c0fa52938c61474a04ec7def48753668a9d8b4ea3a"
MOBILEFACENET_WEBFACE600K_SHA256: str = (
    "9cc6e4a75f0e2bf0b1aed94578f144d15175f357bdc05e815e5c4a02b319eb4f"
)
BUFFALO_SC_ARCHIVE_SHA256: str = "57d31b56b6ffa911c8a73cfc1707c73cab76efe7f13b675a05223bf42de47c72"


@dataclass(frozen=True)
class ModelSpec:
    """Metadata spesifikasi dan integritas satu file model ONNX."""

    name: str
    filename: str
    input_size: tuple[int, int]  # (width, height)
    expected_sha256: str
    source_url: str
    embedding_dim: int | None = None
    license_note: str = "Non-commercial research only (InsightFace Model Zoo)"


SCRFD_500M_SPEC = ModelSpec(
    name="scrfd_500m_kps",
    filename="det_500m.onnx",
    input_size=(640, 640),
    expected_sha256=SCRFD_500M_KPS_SHA256,
    source_url="https://github.com/deepinsight/insightface/releases/download/model-zoo/buffalo_sc.zip",
)

MOBILEFACENET_SPEC = ModelSpec(
    name="mobilefacenet_webface600k",
    filename="w600k_mbf.onnx",
    input_size=(112, 112),
    expected_sha256=MOBILEFACENET_WEBFACE600K_SHA256,
    source_url="https://github.com/deepinsight/insightface/releases/download/model-zoo/buffalo_sc.zip",
    embedding_dim=512,
)


@dataclass(frozen=True)
class DetectorConfig:
    """Parameter model dan postprocessing untuk SCRFD-500M_KPS."""

    input_size: tuple[int, int] = (640, 640)  # (width, height)
    score_threshold: float = 0.50
    nms_iou_threshold: float = 0.40
    max_detections: int = 100
    input_mean: float = 127.5
    input_std: float = 128.0
    expected_sha256: str | None = SCRFD_500M_KPS_SHA256
    require_hash: bool = True
    providers: tuple[str, ...] = ("CPUExecutionProvider",)
    letterbox_pad_value: int = 0  # InsightFace SCRFD memakai zero-padding top-left

    def __post_init__(self) -> None:
        in_w, in_h = self.input_size
        if in_w <= 0 or in_h <= 0:
            raise ValueError(f"input_size harus positif, diterima {self.input_size}.")
        if in_w % 32 != 0 or in_h % 32 != 0:
            raise ValueError(
                f"input_size SCRFD harus kelipatan 32 (max stride minimum), diterima {self.input_size}."
            )
        if not (0.0 < self.score_threshold <= 1.0):
            raise ValueError(
                f"score_threshold harus di rentang (0.0, 1.0], diterima {self.score_threshold}."
            )
        if not (0.0 < self.nms_iou_threshold <= 1.0):
            raise ValueError(
                f"nms_iou_threshold harus di rentang (0.0, 1.0], diterima {self.nms_iou_threshold}."
            )
        if self.max_detections < 0:
            raise ValueError(f"max_detections tidak boleh negatif, diterima {self.max_detections}.")
        if self.input_std <= 0.0:
            raise ValueError(f"input_std harus positif, diterima {self.input_std}.")


@dataclass(frozen=True)
class QualityConfig:
    """Parameter pemeriksaan kualitas wajah (nilai awal sementara).

    Acuan awal: docs/COMPUTER_VISION_DESIGN.md bagian 2.
    Nilai ketajaman (blur), kecerahan, margin posisi, dan geometri landmark
    wajib dikalibrasi ulang pada fase evaluasi dengan kamera target.
    """

    min_face_count: int = 1
    max_faces: int = 1
    min_confidence: float = 0.60
    min_face_size: int = 112  # piksel minimum untuk lebar dan tinggi bbox
    min_blur_variance: float = 40.0  # Laplacian variance pada crop grayscale ukuran tetap
    blur_eval_size: tuple[int, int] = (112, 112)
    min_brightness: float = 50.0  # rata-rata intensitas grayscale (0–255)
    max_brightness: float = 200.0
    min_edge_margin_ratio: float = 0.02  # margin minimum dari tepi frame (proporsi dimensi)
    require_landmarks: bool = True
    min_eye_distance_ratio: float = 0.20  # jarak antar mata / lebar bbox wajah
    max_eye_roll_degrees: float = 25.0  # sudut kemiringan maksimum garis kedua mata
    max_yaw_asymmetry_ratio: float = 0.45  # |proyeksi hidung pada sumbu mata| / (0.5 * jarak mata)


@dataclass(frozen=True)
class AlignmentConfig:
    """Parameter alignment wajah 5 titik ke template ArcFace."""

    output_size: tuple[int, int] = (112, 112)  # (width, height)
    border_value: float = 0.0
    allow_bbox_fallback: bool = False


@dataclass(frozen=True)
class RecognizerConfig:
    """Parameter model dan preprocessing untuk MobileFaceNet@WebFace600K.

    Catatan kontrak lintas-modul:
    ``model_id`` adalah slug logis pada modul CV (``"mobilefacenet_webface600k"``).
    Pada layer F2 (database/service), slug ini dipetakan ke PK UUID tabel
    ``models`` menggunakan pasangan ``(models.name, models.file_sha256)``.
    """

    input_size: tuple[int, int] = (112, 112)  # (width, height)
    embedding_dim: int = 512
    input_mean: float = 127.5
    input_std: float = 127.5
    expected_sha256: str | None = MOBILEFACENET_WEBFACE600K_SHA256
    require_hash: bool = True
    providers: tuple[str, ...] = ("CPUExecutionProvider",)
    normalize_output: bool = True
    model_id: str = "mobilefacenet_webface600k"

    def __post_init__(self) -> None:
        in_w, in_h = self.input_size
        if in_w <= 0 or in_h <= 0:
            raise ValueError(f"input_size harus positif, diterima {self.input_size}.")
        if self.embedding_dim <= 0:
            raise ValueError(f"embedding_dim harus positif, diterima {self.embedding_dim}.")
        if self.input_std <= 0.0:
            raise ValueError(f"input_std harus positif, diterima {self.input_std}.")


# Profil sementara QualityConfig untuk 5 pose registrasi (UC-01 / F4).
# WAJIB dikalibrasi ulang pada F8.2 bersama kamera target.
REGISTRATION_POSES: tuple[str, ...] = ("front", "left", "right", "up", "down")


def quality_config_for_pose(pose: str = "front") -> QualityConfig:
    """Kembalikan profil QualityConfig sementara berdasarkan pose target."""
    normalized = pose.strip().lower()
    if normalized == "front":
        return QualityConfig()
    if normalized in {"left", "right"}:
        return QualityConfig(
            max_yaw_asymmetry_ratio=1.25,
            max_eye_roll_degrees=30.0,
        )
    if normalized in {"up", "down"}:
        return QualityConfig(
            max_yaw_asymmetry_ratio=0.60,
            max_eye_roll_degrees=30.0,
        )
    raise ValueError(
        f"Pose tidak dikenal: '{pose}'. Pilih salah satu dari {list(REGISTRATION_POSES)}."
    )


@dataclass(frozen=True)
class MatcherConfig:
    """Konfigurasi pencocokan wajah berbasis cosine similarity.

    Catatan penting:
    Nilai default ``threshold=0.40`` dan ``margin=0.05`` bersumber dari
    ``docs/COMPUTER_VISION_DESIGN.md`` bagian 3 dan berstatus **SEMENTARA**
    (``calibrated=False``). Nilai ini BUKAN hasil kalibrasi dataset FacePress
    dan tidak boleh dipakai untuk presensi resmi sebelum F8.2 selesai.
    """

    threshold: float = PROVISIONAL_MATCH_THRESHOLD
    margin: float = PROVISIONAL_MATCH_MARGIN
    metric: str = "cosine"
    calibrated: bool = False
    model_id: str = "mobilefacenet_webface600k"
    notes: str = field(
        default="Nilai awal sementara dari COMPUTER_VISION_DESIGN.md; wajib dikalibrasi."
    )

    def __post_init__(self) -> None:
        if self.metric != "cosine":
            raise ValueError(f"Metric '{self.metric}' tidak didukung. Gunakan 'cosine'.")
        if not (-1.0 <= self.threshold <= 1.0):
            raise ValueError(
                f"Threshold cosine similarity harus di rentang [-1.0, 1.0], diterima {self.threshold}."
            )
        if self.margin < 0.0:
            raise ValueError(f"Margin tidak boleh negatif, diterima {self.margin}.")
