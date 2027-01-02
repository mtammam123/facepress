"""FacePress — Model Interface (F1.1).

Abstract base classes dan dataclass kontrak untuk detector, recognizer,
serta hasil pencocokan. Modul ``cv`` tidak mengenal database, HTTP, atau
entitas mahasiswa (identitas galeri berupa string ID buram).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from .model_utils import LoadedModelInfo


@dataclass
class Detection:
    """Hasil deteksi satu wajah dalam koordinat gambar asli."""

    bbox: tuple[float, float, float, float]  # (x1, y1, x2, y2)
    confidence: float
    landmarks: (
        np.ndarray | None
    )  # shape (5, 2) dalam urutan: mata kiri-img, mata kanan-img, hidung, mulut kiri-img, mulut kanan-img


@dataclass
class FaceEmbedding:
    """Hasil ekstraksi embedding wajah.

    ``model_id`` adalah slug logis model pada modul CV (bukan PK UUID database).
    Layer service F2 memetakan slug ini ke tabel ``models`` melalui
    ``(models.name, models.file_sha256)``.
    """

    embedding: np.ndarray  # shape (embedding_dim,), float32
    normalized: bool = False
    model_id: str = "mobilefacenet_webface600k"


@dataclass
class MatchResult:
    """Hasil pencocokan satu pasangan embedding (1:1)."""

    is_match: bool
    similarity: float
    threshold: float
    identity_id: str | None = None


@dataclass
class IdentifyResult:
    """Hasil keputusan pencocokan 1:N terhadap galeri ID buram."""

    status: str  # "MATCHED", "UNKNOWN_FACE", atau "EMPTY_GALLERY"
    identity_id: str | None
    best_similarity: float
    second_best_similarity: float | None
    margin: float | None
    threshold: float
    required_margin: float
    calibrated: bool

    @property
    def is_match(self) -> bool:
        """True jika identitas berhasil diterima melewati threshold dan margin."""
        return self.status == "MATCHED"


@dataclass(frozen=True)
class GalleryEntry:
    """Satu identitas buram dalam galeri beserta daftar sampel embedding-nya."""

    identity_id: str
    embeddings: tuple[FaceEmbedding, ...]


class DetectorInterface(ABC):
    """Antarmuka abstrak untuk face detector."""

    @abstractmethod
    def detect(self, image: np.ndarray) -> list[Detection]:
        """Deteksi wajah dalam gambar BGR (H, W, 3).

        Returns:
            Daftar Detection dalam koordinat gambar asli.
        """

    @abstractmethod
    def warmup(self) -> None:
        """Jalankan dummy inference untuk inisialisasi session/buffer."""

    @property
    @abstractmethod
    def model_info(self) -> LoadedModelInfo:
        """Metadata validasi model yang dimuat."""


class RecognizerInterface(ABC):
    """Antarmuka abstrak untuk face recognizer."""

    @abstractmethod
    def extract(self, aligned_face: np.ndarray) -> FaceEmbedding:
        """Ekstraksi embedding dari wajah ter-align BGR (112, 112, 3)."""

    @abstractmethod
    def extract_batch(self, aligned_faces: Sequence[np.ndarray]) -> list[FaceEmbedding]:
        """Ekstraksi embedding untuk beberapa wajah ter-align."""

    @abstractmethod
    def warmup(self) -> None:
        """Jalankan dummy inference untuk inisialisasi session/buffer."""

    @property
    @abstractmethod
    def embedding_dim(self) -> int:
        """Dimensi vektor embedding keluaran model."""

    @property
    @abstractmethod
    def model_info(self) -> LoadedModelInfo:
        """Metadata validasi model yang dimuat."""
