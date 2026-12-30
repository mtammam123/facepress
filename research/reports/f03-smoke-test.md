# FacePress — Laporan Smoke Test ONNX Runtime (F0.3)

Tanggal: 30 Desember 2026  
Verifikasi oleh: Cline  
Python: 3.13.0 (venv di `backend/.venv`)  
ONNX Runtime: 1.32.0 (GPU)

---

## 1. Ringkasan Eksekutif

| Item | Hasil |
|------|-------|
| Python 3.13.0 | ✅ Tersedia di venv |
| ONNX Runtime GPU 1.32.0 | ✅ Terpasang |
| CPUExecutionProvider | ✅ BERHASIL (inference berjalan) |
| CUDAExecutionProvider | ⚠️ Terdaftar tetapi **fallback ke CPU** (tidak benar-benar menggunakan GPU) |
| Kesimpulan F0.3 | ⚠️ **Sebagian berhasil** — CPU berhasil, CUDA gagal karena CUDA toolkit runtime tidak lengkap |

---

## 2. Pemeriksaan Awal

### 2.1 GPU dan Driver (`nvidia-smi`)

| Item | Nilai |
|------|-------|
| GPU | NVIDIA GeForce RTX 2050 |
| Driver Version | 572.42 |
| CUDA Version (driver-reported) | 12.8 |
| VRAM | 4096 MiB (4 GB) |
| Driver Model | WDDM |

### 2.2 Python

| Item | Nilai |
|------|-------|
| Python | 3.13.0 |
| Lokasi venv | `backend/.venv` |
| Python executable | `backend/.venv\Scripts\python.exe` |

### 2.3 Ketersediaan Wheel

`onnxruntime_gpu-1.32.0-cp313-cp313-win_amd64.whl` tersedia untuk Python 3.13 Windows x64. ✅

---

## 3. Pemasangan Paket

Paket yang diinstal di `backend/.venv`:

| Paket | Versi |
|-------|-------|
| onnxruntime-gpu | 1.32.0 |
| numpy | 2.6.0 |
| flatbuffers | 26.12.11 |
| packaging | 26.4 |
| protobuf | 7.37.1 |

Paket temporer yang diinstal lalu di-uninstall (hanya untuk membuat model uji ONNX): `onnx`, `ml_dtypes`, `coloredlogs`, `humanfriendly`, `mpmath`, `pyreadline3`, `sympy`.

**Tidak ada paket yang diubah di instalasi Python global.**

---

## 4. Hasil Verifikasi Execution Provider

### 4.1 `ort.get_available_providers()`

```
Providers: ['TensorrtExecutionProvider', 'CUDAExecutionProvider', 'CPUExecutionProvider']
```

Tiga provider terdaftar sebagai tersedia.

### 4.2 `CUDAExecutionProvider` — Gagal (Fallback ke CPU)

Saat membuat `InferenceSession` dengan `providers=['CUDAExecutionProvider']`, ONNX Runtime gagal memuat CUDA DLL dan fallback ke CPU:

```
Failed to load cublasLt64_13.dll: Could not find module 'cublasLt64_13.dll'
Failed to load cublas64_13.dll: Could not find module 'cublas64_13.dll'
Failed to load cudart64_13.dll: Could not find module 'cudart64_13.dll'
Failed to create CUDAExecutionProvider. Require cuDNN 9.* and CUDA 13.*, and the latest MSVC runtime.
```

**Penyebab:** ONNX Runtime 1.32.0 membutuhkan CUDA 13.x + cuDNN 9.x, tetapi sistem hanya memiliki driver NVIDIA 572.42 (CUDA 12.8) tanpa CUDA Toolkit runtime libraries yang lengkap. Tidak ada `cublasLt64_13.dll`, `cublas64_13.dll`, atau `cudart64_13.dll` di PATH sistem.

**Status:** CUDAExecutionProvider terdaftar dalam `get_available_providers()` tetapi **tidak benar-benar berfungsi** untuk inference GPU. Semua inference berjalan di CPU (fallback).

### 4.3 `CPUExecutionProvider` — BERHASIL

| Metrik | Nilai |
|--------|-------|
| Status | ✅ BERHASIL |
| Providers aktif | `['CPUExecutionProvider']` |
| Waktu rata-rata (10 run) | 0.170 ms |
| Waktu minimum | 0.065 ms |
| Waktu maksimum | 0.621 ms |
| Model uji | ONNX sederhana (Mul, opset 13, input [1,3,224,224]) |

---

## 5. Kendala yang Ditemukan

| # | Kendala | Detail | Dampak |
|---|---------|--------|--------|
| 1 | CUDA toolkit runtime tidak lengkap | Sistem hanya punya driver NVIDIA 572.42 (CUDA 12.8), tanpa cuDNN 9.x dan CUDA 13.x runtime DLL | CUDAExecutionProvider tidak bisa digunakan; inference fallback ke CPU |
| 2 | ONNX Runtime 1.32.0 butuh CUDA 13.x | Versi terbaru onnxruntime-gpu 1.32.0Dirancang untuk CUDA 13.x, tidak kompatibel dengan CUDA 12.8 driver-only | Perlu CUDA Toolkit 13.x + cuDNN 9.x untuk GPU inference |
| 3 | Python 3.13 vs DEVELOPMENT_GUIDE.md | Dokumen menyebut Python 3.12, sistem pakai 3.13.0 | Semua paket target mendukung 3.13, tapi dokumentasi perlu disesuaikan |

---

## 6. Rekomendasi

### 6.1 Untuk mengaktifkan CUDAExecutionProvider

1. Instal **CUDA Toolkit 12.x** (kompatibel dengan driver 572.42) dari NVIDIA.
2. Instal **cuDNN 8.x atau 9.x** yang kompatibel dengan CUDA 12.x.
3. Pastikan `cublas64_12.dll`, `cublasLt64_12.dll`, `cudart64_12.dll`, dan `cudnn64_8.dll` (atau 9) ada di PATH sistem.
4. Atau gunakan `onnxruntime-gpu` versi yang kompatibel dengan CUDA 12.x (mis. 1.16.x-1.17.x, jika tersedia untuk Python 3.13).

### 6.2 Untuk development saat ini

CPUExecutionProvider berfungsi dengan baik untuk pengembangan awal. Model YOLOv8n-face dan ArcFace ukuran kecil dapat berjalan di CPU dengan RAM 8 GB, meskipun lebih lambat dari GPU.

---

## 7. File yang Dibuat/Diubah

| File | Aksi |
|------|------|
| `backend/.venv/` | Baru (virtual environment, tidak di-commit) |
| `backend/requirements.txt` | Baru (5 dependensi onnxruntime-gpu inti) |
| `backend/smoke_test.py` | Baru (script smoke test, bisa dihapus setelah laporan) |
| `research/reports/f03-smoke-test.md` | Baru (laporan ini) |

---

## 8. Status Checklist F0.3

Menurut `IMPLEMENTATION_PLAN.md`, F0.3 selesai bila: **"Provider aktif terverifikasi"**

| Pemeriksaan | Status |
|-------------|--------|
| CPUExecutionProvider aktif dan berfungsi | ✅ Terverifikasi |
| CUDAExecutionProvider aktif dan berfungsi GPU | ❌ Gagal (fallback ke CPU) |
| requirements.txt terbuat | ✅ |
| Laporan tersimpan | ✅ |

**Kesimpulan:** F0.3 **belum sepenuhnya selesai** karena CUDAExecutionProvider tidak benar-benar berfungsi untuk GPU. Perlu instalasi CUDA Toolkit dan cuDNN sebelum F0.3 dapat ditandai selesai.