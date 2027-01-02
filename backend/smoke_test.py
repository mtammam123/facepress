"""FacePress — ONNX Runtime Smoke Test (F0.3 utility).

Menguji ketersediaan execution provider ONNX Runtime menggunakan model sintetis
sederhana di dalam direktori temporer (otomatis dibersihkan).

Catatan:
Skrip ini memerlukan paket opsional `onnx` (lihat `requirements-verify.txt`).
"""

from __future__ import annotations

import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import onnxruntime as ort


def _build_simple_onnx_model(model_path: Path) -> None:
    """Bangun model ONNX minimal ``output = input * 2.0`` (opset 13)."""
    try:
        import onnx
        from onnx import TensorProto, helper
    except ImportError as exc:
        raise RuntimeError(
            "Paket opsional 'onnx' diperlukan untuk smoke_test.py. "
            "Pasang di venv verifikasi terpisah: pip install -r requirements-verify.txt"
        ) from exc

    x_info = helper.make_tensor_value_info("input", TensorProto.FLOAT, [1, 3, 224, 224])
    y_info = helper.make_tensor_value_info("output", TensorProto.FLOAT, [1, 3, 224, 224])
    two = helper.make_tensor("two", TensorProto.FLOAT, [1], [2.0])
    node = helper.make_node("Mul", ["input", "two"], ["output"])
    graph = helper.make_graph([node], "test_graph", [x_info], [y_info], [two])
    model = helper.make_model(graph)
    while len(model.opset_import) > 0:
        model.opset_import.pop()
    model.opset_import.add().CopyFrom(helper.make_opsetid("", 13))
    onnx.checker.check_model(model)
    onnx.save(model, str(model_path))


def _test_provider(model_path: Path, data: np.ndarray, provider: str) -> dict[str, Any]:
    available = ort.get_available_providers()
    if provider not in available:
        return {
            "status": "TIDAK_TERSEDIA",
            "error": f"Provider {provider} tidak terdaftar (tersedia: {available})",
        }

    try:
        sess = ort.InferenceSession(str(model_path), providers=[provider])
        active = sess.get_providers()
        for _ in range(3):
            sess.run(None, {"input": data})

        times_ms: list[float] = []
        result = None
        for _ in range(10):
            start = time.perf_counter()
            result = sess.run(None, {"input": data})
            times_ms.append((time.perf_counter() - start) * 1000.0)

        assert result is not None
        actual_ok = provider in active
        return {
            "status": "BERHASIL" if actual_ok else "FALLBACK",
            "active_providers": active,
            "output_shape": list(result[0].shape),
            "avg_ms": round(sum(times_ms) / len(times_ms), 3),
            "min_ms": round(min(times_ms), 3),
            "max_ms": round(max(times_ms), 3),
        }
    except Exception as exc:
        return {"status": "GAGAL", "error": f"{type(exc).__name__}: {exc}"}


def main() -> int:
    rng = np.random.default_rng(42)
    data = rng.standard_normal((1, 3, 224, 224)).astype(np.float32)

    with tempfile.TemporaryDirectory(prefix="facepress_smoke_") as tmp_dir:
        model_path = Path(tmp_dir) / "test_simple.onnx"
        try:
            _build_simple_onnx_model(model_path)
        except RuntimeError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2

        print(f"Model ONNX temporer dibuat: {model_path.name}")
        results: dict[str, dict[str, Any]] = {}
        for provider in ("CUDAExecutionProvider", "CPUExecutionProvider"):
            print(f"\n=== Menguji {provider} ===")
            info = _test_provider(model_path, data, provider)
            results[provider] = info
            print(f"Status: {info['status']}")
            for key, value in info.items():
                if key != "status":
                    print(f"  {key}: {value}")

    cpu_ok = results.get("CPUExecutionProvider", {}).get("status") == "BERHASIL"
    cuda_ok = results.get("CUDAExecutionProvider", {}).get("status") == "BERHASIL"
    print("\n===== RINGKASAN SMOKE TEST =====")
    print(f"CPUExecutionProvider: {'LULUS' if cpu_ok else 'GAGAL'}")
    print(f"CUDAExecutionProvider: {'LULUS' if cuda_ok else 'BELUM AKTIF / TIDAK TERSEDIA'}")
    return 0 if cpu_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
