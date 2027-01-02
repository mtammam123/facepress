"""FacePress — ONNX Model Loading & Validation Utilities (F1.1).

Utilitas bersama untuk validasi file model, verifikasi integritas SHA-256,
inspeksi metadata input/output ONNX, dan inisialisasi ONNX Runtime session.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import onnxruntime as ort

from .exceptions import (
    InvalidImageError,
    ModelHashMismatchError,
    ModelLoadError,
    ModelNotFoundError,
    ModelValidationError,
)

logger = logging.getLogger(__name__)

_HASH_CHUNK_BYTES = 1024 * 1024  # 1 MiB
_ALLOWED_MODEL_SUFFIXES = {".onnx"}


@dataclass(frozen=True)
class ModelIOSpec:
    """Ringkasan input/output session ONNX Runtime."""

    name: str
    shape: tuple[object, ...]
    type: str


@dataclass(frozen=True)
class LoadedModelInfo:
    """Informasi hasil validasi dan pemuatan model ONNX."""

    path: Path
    size_bytes: int
    sha256: str
    active_providers: tuple[str, ...]
    requested_providers: tuple[str, ...]
    inputs: tuple[ModelIOSpec, ...]
    outputs: tuple[ModelIOSpec, ...]


def compute_sha256(file_path: str | Path) -> str:
    """Hitung digest SHA-256 (hex huruf kecil) dari sebuah file.

    Args:
        file_path: Path file yang akan di-hash.

    Returns:
        String hex SHA-256 sepanjang 64 karakter.

    Raises:
        ModelNotFoundError: Jika file tidak ditemukan.
        ModelValidationError: Jika path bukan file reguler.
    """
    path = Path(file_path)
    if not path.exists():
        raise ModelNotFoundError(f"File model tidak ditemukan: {path}")
    if not path.is_file():
        raise ModelValidationError(f"Path model bukan file reguler: {path}")

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(_HASH_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_model_file(
    model_path: str | Path,
    expected_sha256: str | None = None,
    *,
    require_hash: bool = False,
) -> tuple[Path, int, str]:
    """Validasi keberadaan, format, ukuran, dan SHA-256 file model ONNX.

    Args:
        model_path: Path menuju file `.onnx`.
        expected_sha256: Hash SHA-256 yang diharapkan (case-insensitive).
        require_hash: Bila True, tolak pemuatan bila ``expected_sha256`` tidak tersedia.

    Returns:
        Tuple ``(resolved_path, size_bytes, actual_sha256)``.

    Raises:
        ModelNotFoundError: File tidak ditemukan.
        ModelValidationError: Bukan file reguler, ekstensi tidak valid, kosong, atau hash wajib tidak ada.
        ModelHashMismatchError: SHA-256 aktual berbeda dengan ``expected_sha256``.
    """
    path = Path(model_path)
    if not path.exists():
        raise ModelNotFoundError(f"File model tidak ditemukan: {path}")
    if not path.is_file():
        raise ModelValidationError(f"Path model bukan file reguler: {path}")
    if path.suffix.lower() not in _ALLOWED_MODEL_SUFFIXES:
        raise ModelValidationError(
            f"Ekstensi file model tidak valid: '{path.suffix}' (harus .onnx)."
        )

    size_bytes = path.stat().st_size
    if size_bytes <= 0:
        raise ModelValidationError(f"File model kosong (0 byte): {path}")

    actual_sha256 = compute_sha256(path)
    if expected_sha256 is None:
        if require_hash:
            raise ModelValidationError(
                f"Verifikasi SHA-256 wajib untuk '{path.name}', tetapi expected_sha256 tidak tersedia."
            )
    else:
        normalized_expected = expected_sha256.strip().lower()
        if len(normalized_expected) != 64 or not all(
            ch in "0123456789abcdef" for ch in normalized_expected
        ):
            raise ModelValidationError("Format expected_sha256 tidak valid; harus 64 karakter hex.")
        if actual_sha256 != normalized_expected:
            raise ModelHashMismatchError(
                f"SHA-256 mismatch untuk {path.name}: "
                f"diharapkan {normalized_expected}, aktual {actual_sha256}"
            )

    return path.resolve(), size_bytes, actual_sha256


def load_onnx_session(
    model_path: str | Path,
    *,
    expected_sha256: str | None = None,
    require_hash: bool = False,
    providers: Sequence[str] | None = None,
    sess_options: ort.SessionOptions | None = None,
) -> tuple[ort.InferenceSession, LoadedModelInfo]:
    """Validasi file model dan buat ONNX Runtime InferenceSession.

    Jika ``providers`` tidak diberikan, gunakan ``["CPUExecutionProvider"]``.
    Provider yang tidak tersedia pada build ONNX Runtime saat ini difilter
    dan dicatat dalam log agar fallback selalu transparan.

    Raises:
        ModelNotFoundError, ModelValidationError, ModelHashMismatchError, ModelLoadError
    """
    resolved_path, size_bytes, sha256 = validate_model_file(
        model_path, expected_sha256=expected_sha256, require_hash=require_hash
    )

    requested = tuple(providers) if providers is not None else ("CPUExecutionProvider",)
    available = set(ort.get_available_providers())
    usable: list[str] = [p for p in requested if p in available]
    if not usable:
        if "CPUExecutionProvider" in available:
            logger.warning(
                "Provider yang diminta %s tidak tersedia (tersedia: %s); fallback ke CPUExecutionProvider.",
                list(requested),
                sorted(available),
            )
            usable = ["CPUExecutionProvider"]
        else:
            raise ModelLoadError(
                f"Tidak ada execution provider yang kompatibel. Diminta: {list(requested)}, tersedia: {sorted(available)}"
            )

    try:
        session = ort.InferenceSession(
            str(resolved_path),
            sess_options=sess_options,
            providers=usable,
        )
    except Exception as exc:
        raise ModelLoadError(f"Gagal memuat model ONNX '{resolved_path.name}': {exc}") from exc

    active = tuple(session.get_providers())
    inputs = tuple(
        ModelIOSpec(name=i.name, shape=tuple(i.shape), type=str(i.type))
        for i in session.get_inputs()
    )
    outputs = tuple(
        ModelIOSpec(name=o.name, shape=tuple(o.shape), type=str(o.type))
        for o in session.get_outputs()
    )

    info = LoadedModelInfo(
        path=resolved_path,
        size_bytes=size_bytes,
        sha256=sha256,
        active_providers=active,
        requested_providers=requested,
        inputs=inputs,
        outputs=outputs,
    )
    logger.info(
        "Model ONNX dimuat: %s (%d byte, SHA-256: %s..., providers: %s)",
        resolved_path.name,
        size_bytes,
        sha256[:16],
        list(active),
    )
    return session, info


def validate_bgr_image(image: np.ndarray) -> np.ndarray:
    """Validasi bahwa input adalah array citra BGR uint8/numeric 3-channel non-kosong."""
    if not isinstance(image, np.ndarray):
        raise InvalidImageError(
            f"Gambar harus bertipe numpy.ndarray, diterima {type(image).__name__}."
        )
    if image.ndim != 3 or image.shape[2] != 3:
        raise InvalidImageError(
            f"Gambar harus memiliki shape (H, W, 3) BGR, diterima {image.shape}."
        )
    if image.shape[0] <= 0 or image.shape[1] <= 0 or image.size == 0:
        raise InvalidImageError("Gambar tidak boleh kosong.")
    return image
