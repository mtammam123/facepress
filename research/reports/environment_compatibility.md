# FacePress — Laporan Kompatibilitas Lingkungan (Sebelum F0.3)

Tanggal: 30 Desember 2026  
Verifikasi oleh: Cline  
Status: **Tidak ada paket yang dipasang atau diubah.** Semua hasil berdasarkan pemeriksaan existentes dan pencarian dokumentasi resmi.

---

## 2. Kompatibilitas Paket dengan Python 3.12 dan 3.13

Berikut adalah hasil verifikasi dari dokumentasi resmi dan PyPI (tid ada paket yang dipasang):

| Paket | Versi Terbaru (PyPI) | Python 3.12 | Python 3.13 | Catatan |
|-------|---------------------|-------------|-------------|---------|
| PyTorch | 2.7.0 | ✅ Didukung | ✅ Didukung | Requires Python 3.11+ |
| ONNX Runtime GPU | 1.32.0 | ✅ Didukung | ✅ Didukung | Release Nov 2026; wheel tersedia untuk cp312 dan cp313 (win_amd64) |
| ONNX Runtime CPU | 1.32.0 | ✅ Didukung | ✅ Didukung | Sama dengan GPU |
| Ultralytics | 8.4.266 | ✅ Didukung | ✅ Didukung | Requires Python >= 3.8 |
| InsightFace | 2.2 | ✅ Didukung | ✅ Didukung | "Python 3.10 or newer is required" |
| OpenCV | 4.10.0.84 | ✅ Didukung | ✅ Didukung | Sudah terpasang di Python 3.13 |

### Rekomendasi Versi Python

| Opsi | Versi | Kelebihan | Kekurangan |
|------|-------|-----------|------------|
| **A (Rekomendasi)** | Python 3.13.0 (eksisting) | Sudah terinstal, semua paket target mendukung 3.13 | `DEVELOPMENT_GUIDE.md` menyebut 3.12; beberapa paket mungkin masih menguji 3.13 kurang matang |
| **B** | Python 3.12 (pasang baru) | Sesuai `DEVELOPMENT_GUIDE.md`, stabil dan teruji luas | Perlu pemasangan Python baru, tidak boleh tanpa persetujuan |

**Rekomendasi:** Gunakan **Python 3.13.0** yang sudah terinstal, karena semua paket target (PyTorch, ONNX Runtime, Ultralytics, InsightFace, OpenCV) telah mendukung Python 3.13. Namun, sebelum memutuskan, perlu melakukan uji instalasi `onnxruntime-gpu` di lingkungan terisolasi (venv) untuk memastikan wheel cp313 tersedia dan berfungsi dengan CUDA 12.8.

---

## 3. PostgreSQL

### 3.1 Status Instalasi

| Item | Nilai |
|------|-------|
| Service | `postgresql-x64-18` |
| Status | **Running** |
| StartType | Automatic |
| DisplayName | PostgreSQL Server 18 |
| Lokasi instalasi | `D:\SoftWare\pbss\` |
| Data directory | `D:\SoftWare\pbss\data` |
| Binary pg_isready | `D:\SoftWare\pbss\bin\pg_isready.exe` |

### 3.2 Hasil Pemeriksaan Koneksi

```
D:\SoftWare\pbss\bin\pg_isready.exe
EXIT_CODE: 0
```

Exit code 0 berarti PostgreSQL Server 18.1 **menerima koneksi** dan siap digunakan.

### 3.3 Catatan

- `psql --version` mengembalikan PostgreSQL 18.1.
- `pg_isready` tidak ada di PATH sistem; perlu menggunakan path lengkap `D:\SoftWare\pbss\bin\pg_isready.exe`.
- Tidak ada perubahan konfigurasi yang dilakukan.

---

## 4. GPU NVIDIA RTX 2050

### 4.1 Spesifikasi (nvidia-smi)

| Item | Nilai |
|------|-------|
| GPU | NVIDIA GeForce RTX 2050 |
| Bus-Id | 00000000:01:00.0 |
| Driver Version | 572.42 |
| CUDA Version | 12.8 |
| VRAM | 4096 MiB (4 GB) |
| Memory Usage (idle) | 1139 MiB / 4096 MiB |
| Driver Model | WDDM |
| GPU Util (idle) | 2% |

### 4.2 Kesiapan ONNX Runtime GPU

| Persyaratan | Nilai Sistem | Status |
|-------------|--------------|--------|
| GPU NVIDIA | RTX 2050 (Compute Capability 7.5) | ✅ |
| Driver NVIDIA | 572.42 | ✅ |
| CUDA (driver-reported) | 12.8 | ✅ |
| VRAM untuk model kecil (YOLOv8n-face + ArcFace) | ~4 GB tersedia | ✅ (cukup untuk inference) |

### 4.3 Kebutuhan CUDA/cuDNN untuk ONNX Runtime GPU

Berdasarkan dokumentasi ONNX Runtime:

- **onnxruntime-gpu 1.32.0** membutuhkan **CUDA 12.x** untuk build CUDA 12.x.
- Sistem memiliki CUDA 12.8 melalui driver 572.42, yang kompatibel.
- cuDNN biasanya dibundel dengan paket onnxruntime-gpu wheel, tidak perlu instalasi terpisah.
- Pastikan tidak memasang baik `onnxruntime` maupun `onnxruntime-gpu` sekaligus (DEVELOPMENT_GUIDE: "Untuk mesin tanpa GPU pasang onnxruntime, jangan keduanya").

---

## 5. Kendala Kompatibilitas

| # | Kendala | Detail | Dampak | Solusi |
|---|---------|--------|--------|--------|
| 1 | Python 3.13 vs dokumentasi 3.12 | `DEVELOPMENT_GUIDE.md` menyebut Python 3.12, sistem hanya punya 3.13.0 | Potensi masalah wheel untuk beberapa paket | Uji `onnxruntime-gpu` cp313 wheel di venv terisolasi sebelum memutuskan |
| 2 | PostgreSQL pg_isready tidak di PATH | `pg_isready.exe` ada di `D:\SoftWare\pbss\bin\` tetapi tidak di PATH | Menyalakan perintah pemeriksaan DB menjadi lebih rumit | Gunakan path lengkap atau tambahkan ke PATH saat development |
| 3 | ONNX Runtime GPU vs CPU | Jangan pasang keduanya sekaligus | Konflik runtime jika keduanya terpasang | Pasang hanya `onnxruntime-gpu` untuk mesin dengan GPU |
| 4 | RAM terbatas (~8 GB) | `DEVELOPMENT_GUIDE.md`: "Hemat memori — satu instance backend, satu worker" | Training dan aplikasi tidak boleh berjalan bersamaan | Satu instance backend, tidak menjalankan training bersama aplikasi |

---

## 6. Perintah Instalasi yang Nantinya Perlu Dijalankan

**Catatan:** Perintah berikut adalah rencana, **belum dijalankan**. Perlu persetujuan pemilik proyek sebelum eksekusi.

### 6.1 Virtual Environment (Python 3.13)

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 6.2 ONNX Runtime GPU (pilih salah satu sesuai kebutuhan)

```powershell
# Untuk mesin dengan GPU NVIDIA (rekomendasi FacePress)
pip install "onnxruntime-gpu[cuda,cudnn]<1.27"

# Verifikasi provider CUDA aktif
python -c "import onnxruntime as o; o.preload_dlls(); print(o.get_available_providers())"
```

### 6.3 Paket Lainnya (belum ditentukan versi pasti)

```powershell
pip install opencv-python-headless numpy pillow
# torch dan ultralytics hanya untuk model export/konversi, bukan runtime aplikasi
# insightface hanya untuk referensi model ArcFace, bukan di runtime aplikasi
```

### 6.4 Verifikasi PostgreSQL

```powershell
"D:\SoftWare\pbss\bin\pg_isready.exe"
```

---

## 7. Rekomendasi Singkat

1. **Python:** Gunakan Python 3.13.0 yang sudah terinstal. Semua paket target mendukung 3.13.
2. **PostgreSQL:** Sudah berjalan dan menerima koneksi. Siap untuk F2.
3. **GPU:** RTX 2050 dengan driver 572.42 dan CUDA 12.8 siap untuk ONNX Runtime GPU.
4. **Sebelum F0.3:** Uji instalasi `onnxruntime-gpu` di venv terisolasi untuk memastikan wheel Python 3.13 tersedia dan CUDA provider aktif.
5. **Tidak ada paket yang dipasang** saat verifikasi ini. Semua instalasi menunggu persetujuan pemilik proyek.