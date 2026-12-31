# FacePress — Development Guide

Versi 0.2 (sinkronisasi pasca-F1) · 1 Januari 2027 · Acuan: SYSTEM_ARCHITECTURE.md

Tujuan: penyiapan alat dan standar kerja. Baseline F1 berjalan pada Python 3.13.0 dan ONNX Runtime CPU.

## 1. Prasyarat (Windows 11)
Git, Python 3.13.0 (aktif di `backend/.venv`; dokumen awal menyebut 3.12), Node.js LTS (v22.20.0 terdeteksi), PostgreSQL 18.1 (native terdeteksi), driver NVIDIA terbaru (opsional jika jalur GPU diaktifkan). Docker tidak dipakai saat development.

## 2. Penyiapan
```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
# Baseline CPU stabil (default F1):
pip install -r requirements.txt
```
Jangan memasang `onnxruntime` dan `onnxruntime-gpu` sekaligus, dan jangan memasang `opencv-python` bersama `opencv-python-headless`. Untuk jalur GPU opsional, gunakan `onnxruntime-gpu<1.27` dengan CUDA 12.x/cuDNN yang cocok (atau CUDA 13.x + cuDNN 9.x untuk `onnxruntime-gpu>=1.27`), lalu pastikan sesi inference benar-benar memakai CUDA (`session.get_providers()`).

Database: buat user dan database terpisah untuk `facepress`, `facepress_demo`, `facepress_test`. Salin `.env.example` ke `.env.<environment>`.

Model: letakkan di `backend/models/` (tidak di-commit) beserta catatan sumber, lisensi, dan SHA-256.

Training/ekspor (bila perlu) memakai venv terpisah di `research/`.

## 3. Standar Kode
| Area | Standar |
|---|---|
| Python | type hints; format dan lint dengan Ruff; pytest |
| React | komponen fungsional; panggilan API hanya di `src/api`; akses kamera dibungkus satu hook |
| Bahasa | identifier kode bahasa Inggris; teks antarmuka bahasa Indonesia |
| Database | semua perubahan lewat migrasi Alembic |
| Konfigurasi | dari env atau tabel `settings`, bukan angka tertanam |

## 4. Git
Branch `main` selalu dapat dijalankan; satu branch per task (`f1.2-detector`). Pesan commit menyebut task ID. Periksa `git status` agar tidak ada model, data, atau rahasia.

## 5. Definisi Selesai
Kriteria di plan terpenuhi, tes dijalankan dan hasilnya dicatat, lint bersih, dokumen terdampak diperbarui.

## 6. Masalah yang Mungkin Terjadi
| Gejala | Periksa |
|---|---|
| Berjalan di CPU padahal ada GPU | versi onnxruntime vs CUDA/cuDNN, `preload_dlls()`, driver |
| Memori habis | hanya satu instance; tutup training dan tab berat |
| Kamera tidak muncul | izin browser; gunakan `localhost` atau HTTPS |
| Akurasi aneh | urutan kanal, normalisasi, urutan landmark saat alignment |
