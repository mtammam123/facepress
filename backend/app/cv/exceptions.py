"""FacePress — Computer Vision Exceptions (F1.1).

Hierarki exception untuk pemrosesan model ONNX, validasi gambar,
alignment wajah, ekstraksi embedding, dan pencocokan.
"""

from __future__ import annotations


class CVError(Exception):
    """Base exception untuk seluruh error pada modul Computer Vision."""


class ModelError(CVError):
    """Base exception untuk kegagalan terkait file atau sesi model."""


class ModelNotFoundError(ModelError, FileNotFoundError):
    """File model tidak ditemukan pada path yang ditentukan."""


class ModelValidationError(ModelError, ValueError):
    """File model tidak valid (bukan file reguler, kosong, atau format/graph rusak)."""


class ModelHashMismatchError(ModelError, ValueError):
    """Hash SHA-256 file model tidak cocok dengan nilai yang diharapkan."""


class ModelLoadError(ModelError, RuntimeError):
    """Gagal memuat model ke dalam ONNX Runtime InferenceSession."""


class InvalidImageError(CVError, ValueError):
    """Input gambar kosong, tipe tidak valid, atau dimensi tidak sesuai."""


class AlignmentError(CVError, ValueError):
    """Gagal melakukan alignment wajah berdasarkan landmark."""


class EmbeddingDimensionError(CVError, ValueError):
    """Dimensi vektor embedding tidak sesuai dengan spesifikasi model."""
