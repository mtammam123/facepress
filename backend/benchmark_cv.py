"""FacePress — Benchmark Awal Pipeline Computer Vision (F1.6).

Mengukur performa aktual pada perangkat saat ini tanpa data fiktif:
- Keberhasilan pemuatan & verifikasi SHA-256 model
- Latensi CPU per tahap (detect, quality, align, recognize, match 1:N, end-to-end)
- Penggunaan RAM proses (Working Set / Peak Working Set via Windows API)
- Ketersediaan GPU / CUDAExecutionProvider & status VRAM (nvidia-smi)
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import onnxruntime as ort

# Pastikan direktori backend ada di sys.path saat dijalankan sebagai skrip langsung.
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.cv import (  # noqa: E402
    MOBILEFACENET_WEBFACE600K_SHA256,
    SCRFD_500M_KPS_SHA256,
    DetectorConfig,
    FaceAligner,
    FaceEmbedding,
    FaceMatcher,
    FaceQualityChecker,
    GalleryEntry,
    MatcherConfig,
    MobileFaceNetRecognizer,
    QualityConfig,
    RecognizerConfig,
    SCRFDDetector,
)

MODELS_DIR = BACKEND_DIR / "models"
DET_MODEL = MODELS_DIR / "det_500m.onnx"
REC_MODEL = MODELS_DIR / "w600k_mbf.onnx"


def get_process_rss_mb() -> dict[str, float | None]:
    """Ambil penggunaan RAM proses aktual (MiB) tanpa dependency eksternal."""
    if os.name == "nt":

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.wintypes.DWORD),
                ("PageFaultCount", ctypes.wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        kernel32.GetCurrentProcess.restype = ctypes.wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            ctypes.wintypes.HANDLE,
            ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
            ctypes.wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = ctypes.wintypes.BOOL
        handle = kernel32.GetCurrentProcess()
        ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        if ok:
            return {
                "rss_mib": round(counters.WorkingSetSize / (1024 * 1024), 2),
                "peak_rss_mib": round(counters.PeakWorkingSetSize / (1024 * 1024), 2),
            }
    return {"rss_mib": None, "peak_rss_mib": None}


def get_gpu_vram_snapshot() -> dict[str, Any]:
    """Periksa status GPU dan VRAM melalui nvidia-smi jika tersedia."""
    nvsmi = shutil.which("nvidia-smi")
    if not nvsmi:
        return {"available": False, "reason": "nvidia-smi tidak ditemukan di PATH"}
    try:
        proc = subprocess.run(
            [
                nvsmi,
                "--query-gpu=name,driver_version,memory.total,memory.used,memory.free",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode != 0:
            return {"available": False, "reason": proc.stderr.strip() or "nvidia-smi gagal"}
        line = proc.stdout.strip().splitlines()[0]
        name, driver, total, used, free = [part.strip() for part in line.split(",")]
        return {
            "available": True,
            "name": name,
            "driver_version": driver,
            "vram_total_mib": int(total),
            "vram_used_mib": int(used),
            "vram_free_mib": int(free),
        }
    except Exception as exc:
        return {"available": False, "reason": str(exc)}


def summarize_ms(samples_ms: list[float]) -> dict[str, float]:
    arr = np.asarray(samples_ms, dtype=np.float64)
    return {
        "runs": int(arr.size),
        "avg_ms": round(float(arr.mean()), 3),
        "min_ms": round(float(arr.min()), 3),
        "max_ms": round(float(arr.max()), 3),
        "p50_ms": round(float(np.percentile(arr, 50)), 3),
        "p95_ms": round(float(np.percentile(arr, 95)), 3),
    }


def make_test_single_face_canvas() -> np.ndarray:
    """Bangun citra uji 640x480 dari sampel legal bawaan paket insightface."""
    import insightface

    sample_path = Path(insightface.__file__).parent / "data" / "images" / "Tom_Hanks_54745.png"
    raw = cv2.imread(str(sample_path))
    if raw is None:
        raise FileNotFoundError(f"Gambar uji bawaan tidak ditemukan: {sample_path}")
    canvas = np.full((480, 640, 3), 128, dtype=np.uint8)
    resized = cv2.resize(raw, (raw.shape[1] * 2, raw.shape[0] * 2))
    y0 = (480 - resized.shape[0]) // 2
    x0 = (640 - resized.shape[1]) // 2
    canvas[y0 : y0 + resized.shape[0], x0 : x0 + resized.shape[1]] = resized
    return canvas


def build_synthetic_gallery(
    anchor_embedding: FaceEmbedding,
    num_identities: int = 50,
    samples_per_identity: int = 5,
) -> list[GalleryEntry]:
    """Buat galeri vektor sintetis HANYA untuk benchmark latensi pencocokan 1:N."""
    rng = np.random.default_rng(12345)
    gallery: list[GalleryEntry] = [GalleryEntry("BENCH-ANCHOR", (anchor_embedding,))]
    for idx in range(1, num_identities):
        samples = []
        for _ in range(samples_per_identity):
            v = rng.standard_normal(512).astype(np.float32)
            v /= np.linalg.norm(v)
            samples.append(
                FaceEmbedding(
                    embedding=v,
                    normalized=True,
                    model_id=anchor_embedding.model_id,
                )
            )
        gallery.append(GalleryEntry(f"BENCH-{idx:03d}", tuple(samples)))
    return gallery


def run_benchmark(warmup_runs: int = 5, timed_runs: int = 50) -> dict[str, Any]:
    report: dict[str, Any] = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "system": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "onnxruntime_version": ort.__version__,
            "onnxruntime_available_providers": ort.get_available_providers(),
            "cpu_count": os.cpu_count(),
        },
        "gpu": get_gpu_vram_snapshot(),
        "memory_before_load": get_process_rss_mb(),
    }

    # 1. Load models + verify SHA-256
    t0 = time.perf_counter()
    detector = SCRFDDetector(
        DET_MODEL,
        config=DetectorConfig(
            input_size=(640, 640),
            score_threshold=0.5,
            nms_iou_threshold=0.4,
            expected_sha256=SCRFD_500M_KPS_SHA256,
            providers=("CPUExecutionProvider",),
        ),
    )
    det_load_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    recognizer = MobileFaceNetRecognizer(
        REC_MODEL,
        config=RecognizerConfig(
            expected_sha256=MOBILEFACENET_WEBFACE600K_SHA256,
            providers=("CPUExecutionProvider",),
        ),
    )
    rec_load_ms = (time.perf_counter() - t0) * 1000.0

    checker = FaceQualityChecker(QualityConfig(min_face_size=100))
    aligner = FaceAligner()
    matcher = FaceMatcher(MatcherConfig(threshold=0.40, margin=0.05))

    detector.warmup()
    recognizer.warmup()

    report["models"] = {
        "detector": {
            "file": detector.model_info.path.name,
            "size_bytes": detector.model_info.size_bytes,
            "sha256": detector.model_info.sha256,
            "active_providers": list(detector.model_info.active_providers),
            "load_time_ms": round(det_load_ms, 2),
        },
        "recognizer": {
            "file": recognizer.model_info.path.name,
            "size_bytes": recognizer.model_info.size_bytes,
            "sha256": recognizer.model_info.sha256,
            "active_providers": list(recognizer.model_info.active_providers),
            "load_time_ms": round(rec_load_ms, 2),
        },
    }
    report["memory_after_load"] = get_process_rss_mb()

    # 2. Prepare legal bundled test image
    img = make_test_single_face_canvas()
    dets = detector.detect(img)
    if len(dets) != 1:
        raise RuntimeError(f"Diharapkan 1 wajah pada citra uji, terdeteksi {len(dets)}")
    aligned = aligner.align(img, dets[0])
    if aligned is None:
        raise RuntimeError("Alignment gagal pada citra uji")
    ref_emb = recognizer.extract(aligned)
    gallery = build_synthetic_gallery(ref_emb, num_identities=50, samples_per_identity=5)

    # 3. Warmup
    for _ in range(warmup_runs):
        d = detector.detect(img)
        checker.check(d, image=img)
        a = aligner.align(img, d[0])
        assert a is not None
        e = recognizer.extract(a)
        matcher.identify(e, gallery)

    # 4. Timed CPU benchmarks per stage
    det_times: list[float] = []
    qual_times: list[float] = []
    align_times: list[float] = []
    rec_times: list[float] = []
    match_times: list[float] = []
    e2e_times: list[float] = []

    for _ in range(timed_runs):
        t_all = time.perf_counter()

        t = time.perf_counter()
        d = detector.detect(img)
        det_times.append((time.perf_counter() - t) * 1000.0)

        t = time.perf_counter()
        q = checker.check(d, image=img)
        qual_times.append((time.perf_counter() - t) * 1000.0)

        t = time.perf_counter()
        a = aligner.align(img, q.selected_detection or d[0])
        align_times.append((time.perf_counter() - t) * 1000.0)
        assert a is not None

        t = time.perf_counter()
        e = recognizer.extract(a)
        rec_times.append((time.perf_counter() - t) * 1000.0)

        t = time.perf_counter()
        matcher.identify(e, gallery)
        match_times.append((time.perf_counter() - t) * 1000.0)

        e2e_times.append((time.perf_counter() - t_all) * 1000.0)

    report["cpu_latency_ms"] = {
        "detect_640x640": summarize_ms(det_times),
        "quality_check": summarize_ms(qual_times),
        "align_112x112": summarize_ms(align_times),
        "recognize_512d": summarize_ms(rec_times),
        "match_1toN_50id_250vec": summarize_ms(match_times),
        "end_to_end": summarize_ms(e2e_times),
    }
    report["memory_after_benchmark"] = get_process_rss_mb()

    # 5. Functional verification on sample flipped image & group image
    flipped = cv2.flip(img, 1)
    f_det = detector.detect(flipped)[0]
    f_aligned = aligner.align(flipped, f_det)
    if f_aligned is None:
        raise RuntimeError("Alignment gagal pada citra uji flip")
    f_emb = recognizer.extract(f_aligned)
    same_match = matcher.identify(f_emb, gallery)

    import insightface

    group_path = Path(insightface.__file__).parent / "data" / "images" / "t1.jpg"
    group_img = cv2.imread(str(group_path))
    if group_img is None:
        raise FileNotFoundError(f"Gambar uji grup tidak ditemukan: {group_path}")
    group_dets = detector.detect(group_img)
    group_quality = checker.check(group_dets, image=group_img)
    diff_aligned = aligner.align(group_img, group_dets[0])
    if diff_aligned is None:
        raise RuntimeError("Alignment gagal pada citra uji grup")
    diff_emb = recognizer.extract(diff_aligned)
    diff_match = matcher.identify(diff_emb, gallery)

    report["sanity_checks"] = {
        "single_face_detected": len(dets),
        "single_face_quality_ok": q.is_acceptable,
        "single_face_blur_score": round(q.blur_score, 2) if q.blur_score is not None else None,
        "single_face_brightness": round(q.brightness_score, 2)
        if q.brightness_score is not None
        else None,
        "embedding_dim": int(ref_emb.embedding.shape[0]),
        "embedding_l2_norm": round(float(np.linalg.norm(ref_emb.embedding)), 6),
        "same_identity_flipped_similarity": round(same_match.best_similarity, 6),
        "same_identity_matched": same_match.is_match,
        "different_identity_similarity": round(diff_match.best_similarity, 6),
        "different_identity_status": diff_match.status,
        "multi_face_detected": len(group_dets),
        "multi_face_quality_error": group_quality.error_code,
    }

    # 6. Check CUDAExecutionProvider status
    report["gpu_provider_check"] = {
        "cuda_listed_in_ort": "CUDAExecutionProvider" in ort.get_available_providers(),
        "cuda_tested": False,
        "note": (
            "CUDAExecutionProvider tidak tersedia pada build ONNX Runtime yang terpasang di venv "
            "(keduanya onnxruntime dan onnxruntime-gpu 1.32.0 terpasang; CPU build menimpa GPU build, "
            "serta ort 1.32.0 memerlukan CUDA 13.x + cuDNN 9.x sesuai laporan F0.3)."
            if "CUDAExecutionProvider" not in ort.get_available_providers()
            else "CUDAExecutionProvider terdaftar."
        ),
    }

    return report


def main() -> None:
    results = run_benchmark(warmup_runs=5, timed_runs=50)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
