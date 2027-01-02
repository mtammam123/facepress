"""FacePress — Unit & API Tests F2.1: Backend Foundation, Config & Error Contract."""

from __future__ import annotations

import base64
import os

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import AppError
from app.main import create_app


def _valid_key_b64() -> str:
    return base64.b64encode(os.urandom(32)).decode("ascii")


def _make_settings(**overrides: object) -> Settings:
    defaults: dict[str, object] = {
        "app_env": "test",
        "database_url": "postgresql+psycopg://user:pass@localhost:5432/facepress_test",
        "jwt_secret": "x" * 40,
        "embedding_key": _valid_key_b64(),
        "cors_origins": "http://localhost:5173",
        "liveness_mode": "off",
    }
    defaults.update(overrides)
    return Settings(**defaults)  # type: ignore[arg-type]


def test_settings_valid_environments() -> None:
    for env, db in (
        ("development", "facepress"),
        ("production", "facepress"),
        ("demo", "facepress_demo"),
        ("test", "facepress_test"),
    ):
        cfg = _make_settings(
            app_env=env,
            database_url=f"postgresql+psycopg://u:p@localhost:5432/{db}",
        )
        assert cfg.app_env == env
        assert cfg.db_name == db
        assert len(cfg.embedding_key_bytes) == 32


@pytest.mark.parametrize(
    ("overrides", "match"),
    [
        ({"database_url": "sqlite:///./test.db"}, "PostgreSQL"),
        (
            {"app_env": "demo", "database_url": "postgresql+psycopg://u:p@localhost/facepress"},
            "_demo",
        ),
        (
            {"app_env": "test", "database_url": "postgresql+psycopg://u:p@localhost/facepress"},
            "_test",
        ),
        (
            {
                "app_env": "production",
                "database_url": "postgresql+psycopg://u:p@localhost/facepress_demo",
            },
            "tidak boleh memakai database demo/test",
        ),
        (
            {
                "app_env": "production",
                "database_url": "postgresql+psycopg://u:p@localhost/facepress",
                "jwt_secret": "short",
            },
            "minimal 32",
        ),
        (
            {
                "app_env": "production",
                "database_url": "postgresql+psycopg://u:p@localhost/facepress",
                "jwt_secret": "replace-with-super-secret-value-123456",
            },
            "placeholder",
        ),
        ({"embedding_key": "not-valid-base64!!!"}, "base64"),
        ({"embedding_key": base64.b64encode(b"short").decode("ascii")}, "32 byte"),
        (
            {
                "app_env": "demo",
                "database_url": "postgresql+psycopg://u:p@localhost/facepress_demo",
                "liveness_mode": "enforce",
            },
            "LIVENESS_MODE",
        ),
        (
            {
                "app_env": "production",
                "database_url": "postgresql+psycopg://u:p@localhost/facepress",
                "cors_origins": "   ",
            },
            "CORS_ORIGINS",
        ),
    ],
)
def test_settings_rejects_invalid_startup_config(overrides: dict[str, object], match: str) -> None:
    with pytest.raises(ValidationError, match=match):
        _make_settings(**overrides)


def test_health_endpoint_and_request_id() -> None:
    app = create_app(_make_settings())
    client = TestClient(app)

    resp = client.get("/api/v1/health", headers={"X-Request-ID": "req-test-123"})
    assert resp.status_code == 200
    assert resp.headers["X-Request-ID"] == "req-test-123"
    body = resp.json()
    assert body["status"] == "ok"
    assert body["app_env"] == "test"
    assert body["ort_provider"] == "cpu"
    assert body["liveness_mode"] == "off"
    assert body["request_id"] == "req-test-123"


def test_production_disables_openapi_docs() -> None:
    app = create_app(
        _make_settings(
            app_env="production",
            database_url="postgresql+psycopg://u:p@localhost:5432/facepress",
            jwt_secret="p" * 48,
        )
    )
    client = TestClient(app)
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_standardized_error_format() -> None:
    app = create_app(_make_settings())
    test_router = APIRouter()

    @test_router.get("/boom")
    def boom() -> None:
        raise AppError(code="SESSION_EXPIRED", message="Sesi tidak aktif", status_code=409)

    app.include_router(test_router, prefix="/api/v1")
    client = TestClient(app)

    resp = client.get("/api/v1/boom")
    assert resp.status_code == 409
    data = resp.json()
    assert data["error"]["code"] == "SESSION_EXPIRED"
    assert data["error"]["message"] == "Sesi tidak aktif"
    assert data["error"]["details"] is None
    assert "request_id" in data
    assert resp.headers["X-Request-ID"] == data["request_id"]
