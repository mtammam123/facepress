"""FacePress — Logging Configuration (F2.1).

Mengatur format log aplikasi yang rapi dan menghindari pencatatan
data sensitif (gambar, embedding, password, atau token).
"""

from __future__ import annotations

import logging


def configure_logging(level: str = "INFO") -> None:
    """Inisialisasi root logger bila belum dikonfigurasi."""
    root = logging.getLogger()
    if root.handlers:
        return
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
