"""FacePress — Application Configuration & Startup Validation (F2.1).

Memvalidasi environment, nama database, rahasia JWT, kunci AES-256 embedding,
dan mode liveness saat aplikasi start. Konfigurasi yang tidak valid akan
langsung menggagalkan startup (fail-fast).
"""

from __future__ import annotations

import base64
import binascii
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AppEnv = Literal["development", "demo", "test", "production"]
OrtProvider = Literal["auto", "cuda", "cpu"]
LivenessMode = Literal["off", "observe", "enforce"]

_PLACEHOLDER_MARKERS = ("change-me", "changeme", "replace-with", "example", "secret-key")


class Settings(BaseSettings):
    """Konfigurasi aplikasi FacePress berbasis environment variable."""

    model_config = SettingsConfigDict(
        env_file=None,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "FacePress API"
    app_env: AppEnv = "development"
    api_prefix: str = "/api/v1"

    database_url: str = Field(..., description="PostgreSQL SQLAlchemy connection URL")
    jwt_secret: str = Field(..., description="Secret key untuk signing JWT (min 32 karakter)")
    embedding_key: str = Field(
        ..., description="Kunci AES-256-GCM 32 byte dalam format base64 standar"
    )

    cors_origins: str = "http://localhost:5173"
    model_dir: str = "models"
    ort_provider: OrtProvider = "cpu"
    liveness_mode: LivenessMode = "off"
    institution_tz: str = "Asia/Jakarta"

    access_token_expire_minutes: int = Field(default=15, ge=1, le=120)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    max_upload_bytes: int = Field(default=5 * 1024 * 1024, ge=1024)

    @property
    def cors_origins_list(self) -> list[str]:
        """Daftar origin CORS yang diizinkan (tanpa spasi/string kosong)."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def db_name(self) -> str:
        """Ekstrak nama database dari ``DATABASE_URL``."""
        parsed = urlparse(self.database_url)
        return parsed.path.lstrip("/").strip()

    @property
    def embedding_key_bytes(self) -> bytes:
        """Decode ``EMBEDDING_KEY`` base64 menjadi 32 byte mentah."""
        return base64.b64decode(self.embedding_key, validate=True)

    @property
    def model_path(self) -> Path:
        """Path direktori model ONNX."""
        return Path(self.model_dir)

    @model_validator(mode="after")
    def validate_startup_invariants(self) -> Settings:
        """Pastikan seluruh invariant keamanan dan isolasi environment terpenuhi."""
        # 1. Database URL & isolasi nama DB per APP_ENV
        parsed = urlparse(self.database_url)
        if not parsed.scheme.startswith("postgresql"):
            raise ValueError(
                f"DATABASE_URL harus menggunakan PostgreSQL, diterima scheme '{parsed.scheme}'."
            )
        db_name = self.db_name
        if not db_name:
            raise ValueError("DATABASE_URL harus mencantumkan nama database.")

        db_lower = db_name.lower()
        if self.app_env == "demo" and not db_lower.endswith("_demo"):
            raise ValueError(
                f"APP_ENV=demo wajib memakai database berakhiran '_demo', diterima '{db_name}'."
            )
        if self.app_env == "test" and not db_lower.endswith("_test"):
            raise ValueError(
                f"APP_ENV=test wajib memakai database berakhiran '_test', diterima '{db_name}'."
            )
        if self.app_env in {"development", "production"} and (
            db_lower.endswith("_demo") or db_lower.endswith("_test")
        ):
            raise ValueError(
                f"APP_ENV={self.app_env} tidak boleh memakai database demo/test ('{db_name}')."
            )

        # 2. JWT secret
        secret = self.jwt_secret.strip()
        if not secret:
            raise ValueError("JWT_SECRET tidak boleh kosong.")
        if self.app_env in {"production", "demo", "development"} and len(secret) < 32:
            raise ValueError("JWT_SECRET minimal 32 karakter.")
        if self.app_env == "production" and any(m in secret.lower() for m in _PLACEHOLDER_MARKERS):
            raise ValueError("JWT_SECRET tidak boleh memakai nilai placeholder di production.")

        # 3. AES-256 embedding key (32 byte base64)
        key_raw = self.embedding_key.strip()
        if not key_raw:
            raise ValueError("EMBEDDING_KEY tidak boleh kosong.")
        try:
            decoded = base64.b64decode(key_raw, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("EMBEDDING_KEY harus berupa base64 yang valid.") from exc
        if len(decoded) != 32:
            raise ValueError(
                f"EMBEDDING_KEY harus tepat 32 byte setelah decode base64, diterima {len(decoded)} byte."
            )

        # 4. Aturan khusus demo
        if self.app_env == "demo" and self.liveness_mode != "off":
            raise ValueError("LIVENESS_MODE wajib 'off' saat APP_ENV=demo.")

        # 5. CORS origin minimal
        if self.app_env == "production" and not self.cors_origins_list:
            raise ValueError("CORS_ORIGINS wajib diisi pada APP_ENV=production.")

        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Ambil singleton Settings dari environment process."""
    return Settings()  # type: ignore[call-arg]
