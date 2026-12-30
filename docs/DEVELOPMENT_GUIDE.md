# FacePress — Development Guide

Versi 0.1 · Acuan: SYSTEM_ARCHITECTURE.md

Tujuan: penyiapan alat dan standar kerja. Versi adalah kandidat sampai F0 selesai; perintah belum diuji.

## 1. Prasyarat (Windows 11)
Git, Python 3.12, Node.js LTS, PostgreSQL 16+ (native), driver NVIDIA terbaru, VS Code dengan Cline. Docker tidak dipakai saat development.

## 2. Penyiapan
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
# requirements dibuat pada F0; kandidat GPU:
pip install "onnxruntime-gpu[cuda,cudnn]<1.27"
python -c "import onnxruntime as o; o.preload_dlls(); print(o.get_available_providers())"
```
Daftar provider hanya menunjukkan yang tersedia di paket. Pastikan sesi inference benar-benar memakai CUDA (`session.get_providers()`). Untuk mesin tanpa GPU pasang `onnxruntime`, jangan keduanya.

Database: buat user dan database terpisah untuk `facepress`, `facepress_demo`, `facepress_test`. Salin `.env.example` ke `.env.<environment>`.

Model: letakkan di `models/` (tidak di-commit) beserta catatan sumber, lisensi, dan SHA-256.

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
