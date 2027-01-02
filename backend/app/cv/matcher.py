"""FacePress — Face Matcher (F1.5).

Implementasi pencocokan wajah berbasis cosine similarity yang sepenuhnya
terpisah dari deteksi wajah dan ekstraksi embedding.

Mendukung:
- Pencocokan 1:1 (`match_single`, `match`)
- Identifikasi 1:N (`identify`) dengan aturan threshold `T` dan margin `M`
  sesuai `docs/COMPUTER_VISION_DESIGN.md` bagian 3.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

import numpy as np

from .config import MatcherConfig
from .exceptions import EmbeddingDimensionError
from .interface import FaceEmbedding, GalleryEntry, IdentifyResult, MatchResult

logger = logging.getLogger(__name__)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Hitung cosine similarity antara dua vektor embedding 1D.

    Raises:
        EmbeddingDimensionError: Jika dimensi kedua vektor tidak sama.
    """
    vec_a = np.asarray(a, dtype=np.float32).reshape(-1)
    vec_b = np.asarray(b, dtype=np.float32).reshape(-1)
    if vec_a.shape[0] != vec_b.shape[0]:
        raise EmbeddingDimensionError(
            f"Dimensi embedding tidak cocok: {vec_a.shape[0]} vs {vec_b.shape[0]}."
        )
    if vec_a.size == 0 or not np.all(np.isfinite(vec_a)) or not np.all(np.isfinite(vec_b)):
        return 0.0
    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    score = float(np.dot(vec_a, vec_b) / (norm_a * norm_b))
    return float(np.clip(score, -1.0, 1.0))


class FaceMatcher:
    """Pencocok embedding wajah berbasis cosine similarity."""

    def __init__(self, config: MatcherConfig | None = None) -> None:
        """Inisialisasi matcher.

        Jika ``config`` tidak diberikan, menggunakan ``MatcherConfig()`` dengan
        nilai **sementara** (``threshold=0.40``, ``margin=0.05``, ``calibrated=False``)
        dari ``docs/COMPUTER_VISION_DESIGN.md``.
        """
        self.config = config or MatcherConfig()
        if not self.config.calibrated:
            logger.debug(
                "FaceMatcher aktif dengan threshold sementara T=%.3f, M=%.3f (belum dikalibrasi).",
                self.config.threshold,
                self.config.margin,
            )

    def _validate_model_id(self, embedding: FaceEmbedding) -> None:
        if (
            self.config.model_id
            and embedding.model_id
            and embedding.model_id != self.config.model_id
        ):
            raise ValueError(
                f"Ketidaksesuaian model_id: embedding berasal dari '{embedding.model_id}', "
                f"matcher mengharapkan '{self.config.model_id}'."
            )

    def match(
        self,
        query_embedding: FaceEmbedding,
        reference_embeddings: Sequence[FaceEmbedding],
    ) -> list[MatchResult]:
        """Cocokkan query terhadap daftar embedding referensi (1:1 per item)."""
        self._validate_model_id(query_embedding)
        results: list[MatchResult] = []
        for ref in reference_embeddings:
            self._validate_model_id(ref)
            sim = cosine_similarity(query_embedding.embedding, ref.embedding)
            results.append(
                MatchResult(
                    is_match=sim >= self.config.threshold,
                    similarity=sim,
                    threshold=self.config.threshold,
                )
            )
        return results

    def match_single(
        self,
        query_embedding: FaceEmbedding,
        reference_embedding: FaceEmbedding,
    ) -> MatchResult:
        """Cocokkan query dengan satu embedding referensi."""
        return self.match(query_embedding, [reference_embedding])[0]

    def find_best_match(
        self,
        query_embedding: FaceEmbedding,
        reference_embeddings: Sequence[FaceEmbedding],
    ) -> MatchResult | None:
        """Cari referensi dengan similarity tertinggi, atau None jika kosong."""
        if not reference_embeddings:
            return None
        results = self.match(query_embedding, reference_embeddings)
        return max(results, key=lambda r: r.similarity)

    def identify(
        self,
        query_embedding: FaceEmbedding,
        gallery: Sequence[GalleryEntry],
    ) -> IdentifyResult:
        """Identifikasi 1:N terhadap galeri ID buram dengan aturan threshold & margin.

        Aturan keputusan:
        1. Skor tiap identitas = similarity maksimum dari seluruh sampelnya.
        2. ``s1`` = skor tertinggi, ``s2`` = skor tertinggi identitas lain.
        3. Terima (``MATCHED``) jika ``s1 >= T`` DAN (galeri hanya 1 identitas
           ATAU ``s1 - s2 >= M``).
        4. Selain itu kembalikan ``UNKNOWN_FACE`` dengan ``identity_id=None``
           sehingga kandidat tidak terungkap.
        """
        self._validate_model_id(query_embedding)
        valid_entries = [entry for entry in gallery if len(entry.embeddings) > 0]
        if not valid_entries:
            return IdentifyResult(
                status="EMPTY_GALLERY",
                identity_id=None,
                best_similarity=0.0,
                second_best_similarity=None,
                margin=None,
                threshold=self.config.threshold,
                required_margin=self.config.margin,
                calibrated=self.config.calibrated,
            )

        scored: list[tuple[str, float]] = []
        for entry in valid_entries:
            max_sim = -1.0
            for sample in entry.embeddings:
                self._validate_model_id(sample)
                sim = cosine_similarity(query_embedding.embedding, sample.embedding)
                if sim > max_sim:
                    max_sim = sim
            scored.append((entry.identity_id, max_sim))

        scored.sort(key=lambda item: item[1], reverse=True)
        best_id, s1 = scored[0]
        s2: float | None = scored[1][1] if len(scored) > 1 else None
        actual_margin: float | None = (s1 - s2) if s2 is not None else None

        passes_threshold = s1 >= self.config.threshold
        passes_margin = s2 is None or (
            actual_margin is not None and actual_margin >= self.config.margin
        )

        if passes_threshold and passes_margin:
            return IdentifyResult(
                status="MATCHED",
                identity_id=best_id,
                best_similarity=s1,
                second_best_similarity=s2,
                margin=actual_margin,
                threshold=self.config.threshold,
                required_margin=self.config.margin,
                calibrated=self.config.calibrated,
            )

        return IdentifyResult(
            status="UNKNOWN_FACE",
            identity_id=None,
            best_similarity=s1,
            second_best_similarity=s2,
            margin=actual_margin,
            threshold=self.config.threshold,
            required_margin=self.config.margin,
            calibrated=self.config.calibrated,
        )

    @staticmethod
    def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        """Alias kompatibilitas untuk fungsi ``cosine_similarity``."""
        return cosine_similarity(a, b)

    def is_match(self, similarity: float) -> bool:
        """Periksa apakah similarity memenuhi threshold."""
        return similarity >= self.config.threshold
