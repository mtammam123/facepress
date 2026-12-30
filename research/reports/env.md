# FacePress — Laporan Pemeriksaan Lingkungan (F0.2)

Tanggal: 30 Desember 2026  
Verifikasi oleh: Cline

## 1. Sistem Operasi dan Perangkat

| Item | Nilai |
|------|-------|
| OS | Microsoft Windows 11 Home Single Language |
| Build | 10.0.26300 N/A Build 26300 |
| Manufacturer | Acer |
| Model | Nitro ANV15-51 |
| Total Physical Memory | 7.896 GB (~8 GB) |

## 2. NVIDIA GPU dan Driver (`nvidia-smi`)

| Item | Nilai |
|------|-------|
| NVIDIA-SMI | 572.42 |
| Driver Version | 572.42 |
| CUDA Version | 12.8 |
| GPU | NVIDIA GeForce RTX 2050 |
| Bus-Id | 00000000:01:00.0 |
| Memory | 4096 MiB (4 GB) |
| Memory Usage (idle) | 1073 MiB / 4096 MiB |
| Driver Model | WDDM |

GPU terdeteksi dan siap digunakan. RTX 2050 memiliki 4 GB VRAM, cukup untuk inference ONNX Runtime dengan model YOLOv8n-face + ArcFace ukuran kecil.

## 3. Python

| Item | Nilai |
|------|-------|
| Python | 3.13.0 |
| python3 | Tidak ditemukan (Microsoft Store alias) |
| py (py launcher) | Python 3.13.0 |

### ⚠️ Catatan: Python 3.13.0, bukan 3.12

`DEVELOPMENT_GUIDE.md` menentukan Python 3.12. Sistem saat ini memasang Python 3.13.0. Ini bukan masalah untuk pemeriksaan F0.2, tetapi perlu diperhatikan sebelum memasang `onnxruntime-gpu` — beberapa paket mungkin belum memiliki wheel untuk Python 3.13.

## 4. Node.js dan npm

| Item | Nilai |
|------|-------|
| Node.js | v22.20.0 |
| npm | 11.11.1 |

Node.js LTS tersedia. Sesuai dengan `DEVELOPMENT_GUIDE.md`.

## 5. PostgreSQL

| Item | Nilai |
|------|-------|
| psql (PostgreSQL) | 18.1 |
| pg_isready | Tidak dikenal (tidak ada di PATH atau belum diinstal) |

PostgreSQL client (psql) tersedia, tetapi `pg_isready` tidak dapat dijalankan. Perlu memastikan PostgreSQL server sedang berjalan dan dapat diakses sebelum memulai F2.

## 6. Kesimpulan Kondisi Awal

| Pemeriksaan | Status | Keterangan |
|-------------|--------|------------|
| Git repository | ✅ Sudah diinisialisasi | Branch `master`, commit awal sudah dibuat |
| .gitignore | ✅ Sudah dibuat | Cakupan model, data, `.env`, foto wajah, embedding |
| NVIDIA GPU | ✅ Terdeteksi | RTX 2050, driver 572.42, CUDA 12.8 |
| Python | ⚠️ Versi tidak sesuai | 3.13.0, dokumentasi mengharapkan 3.12 |
| Node.js | ✅ Tersedia | v22.20.0, npm 11.11.1 |
| PostgreSQL | ⚠️ Server tidak diverifikasi | psql 18.1 tersedia, `pg_isready` tidak dikenal |

## 7. Rekomendasi Langkah Berikutnya

1. Verifikasi apakah PostgreSQL server berjalan (`pg_isready` atau melalui layanan Windows).
2. Pertimbangkan pemasangan Python 3.12 sesuai `DEVELOPMENT_GUIDE.md` sebelum memasang `onnxruntime-gpu`.
3. Jika Python 3.13 dipakai, uji ketersediaan wheel `onnxruntime-gpu` untuk versi tersebut sebelum memutuskan.
4. Lanjutkan ke F0.3 (smoke test ONNX Runtime CUDA dan CPU) setelah persetujuan pemilik proyek.