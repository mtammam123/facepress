# FacePress — Laporan Finalisasi Fase F1

Tanggal: 1 Januari 2027  
Commit baseline F1: `26c0237`  
Lingkungan: Windows 11, Python `3.13.0` (`backend/.venv`), ONNX Runtime `1.32.0` (`CPUExecutionProvider`)

---

## 1. Ringkasan Eksekutif

Finalisasi fase **F1 (Inti Computer Vision)** telah diselesaikan tanpa mengganti model teruji, tanpa mengubah judul penelitian, tanpa mengubah `backend/.venv` secara destruktif, dan tanpa memulai F2.

- **Keputusan model aktif:** `SCRFD-500M_KPS` (`det_500m.onnx`) + `MobileFaceNet@WebFace600K` (`w600k_mbf.onnx`) via ONNX Runtime CPU.
- **Dokumentasi:** Disinkronkan agar mencerminkan implementasi aktual F1 sambil mempertahankan judul penelitian awal hingga ada persetujuan perubahan resmi.
- **Dependensi:** `backend/requirements.txt` dirapikan menjadi baseline CPU bebas konflik; akar penyebab konflik paket di `backend/.venv` telah teridentifikasi.
- **Pengujian:** **`58 passed, 2 warnings in 6.79s`**.

---

## 2. Finalisasi Keputusan Model & Alasan Pemilihan

Implementasi pada `backend/app/cv/` tetap sesuai desain F1 (commit `26c0237`):
- **Detector:** `SCRFD-500M_KPS` (`det_500m.onnx`, 2.524.817 byte, SHA-256 `5e4447f50245bbd7966bd6c0fa52938c61474a04ec7def48753668a9d8b4ea3a`).
- **Recognizer:** `MobileFaceNet@WebFace600K` (`w600k_mbf.onnx`, 13.616.099 byte, SHA-256 `9cc6e4a75f0e2bf0b1aed94578f144d15175f357bdc05e815e5c4a02b319eb4f`).
- **Sumber resmi:** `https://github.com/deepinsight/insightface/releases/download/model-zoo/buffalo_sc.zip` (SHA-256 `57d31b56b6ffa911c8a73cfc1707c73cab76efe7f13b675a05223bf42de47c72`).
- **Alasan pemilihan:**
  1. Sangat ringan (~15,4 MiB total), cocok untuk laptop RAM 8 GB (`peak RSS 192 MiB` pada F1.6).
  2. Native ONNX dengan 5 facial landmark untuk alignment ArcFace tanpa perlu paket `ultralytics` atau `torch` di runtime.
  3. Performa CPU cepat (`p95 end-to-end 223,47 ms`, jauh di bawah target awal `NFR-02` ≤ 3000 ms).
  4. Menghindari risiko kewajiban copyleft GPL-3.0 / AGPL-3.0 pada Ultralytics YOLOv8 / YOLOv8-face.
- **Keterbatasan lisensi:**
  - Kode InsightFace berlisensi **MIT**.
  - Bobot pretrained **`buffalo_sc` (`det_500m.onnx`, `w600k_mbf.onnx`) berlisensi `non-commercial research only`**. Layak untuk prototype akademik, tetapi **tidak boleh** dipakai untuk pilot operasional/komersial tanpa lisensi tertulis dari InsightFace (`recognition-oss-pack@insightface.ai`) atau penggantian model berlisensi permisif.
  - Tidak ada file bobot ONNX, foto wajah, atau embedding yang dimasukkan ke Git.

---

## 3. Perubahan yang Dilakukan

| File | Perubahan |
|---|---|
| `docs/PROJECT_OVERVIEW.md` | Versi `0.3`: judul penelitian **dipertahankan**; ditambah catatan sinkronisasi model F0.4/F1; perbarui G2, kelayakan teknis/perangkat, item ditunda, dan tabel status dokumentasi. |
| `docs/COMPUTER_VISION_DESIGN.md` | Versi `0.2`: perbarui diagram pipeline, spesifikasi SCRFD-500M_KPS (zero-pad top-left, 9 tensor FPN, `(x−127.5)/128.0`), tabel 6 cek kualitas & 10 kode error, alignment, MobileFaceNet (`w600k_mbf.onnx`), antarmuka modul aktual, dan status runtime CPU baseline + lisensi. |
| `docs/SYSTEM_ARCHITECTURE.md` | Versi `0.3`: perbarui `AD-02`, `AD-03`, `AD-04`, `AD-05`, tabel teknologi (Python 3.13.0, CPU baseline, headless OpenCV, PostgreSQL 18.1), tabel lisensi (`buffalo_sc` aktif vs YOLOv8 tidak dipakai), diagram arsitektur, dan path `backend/models/`. |
| `CLAUDE.md` | Perbarui ringkasan model aktual F1, status selesai/finalisasi F1 (jangan mulai F2 sebelum disetujui), dan larangan impor `insightface` di kode runtime `backend/app/`. |
| `README.md` | Perbarui status per 1 Januari 2027, ringkasan pipeline aktual F1, serta catatan K3/K4. Judul proyek dipertahankan. |
| `docs/RESEARCH_METHODOLOGY.md` | Selaraskan catatan model pada RQ1 (judul awal tetap disebutkan) dan bagian mAP. |
| `docs/DEVELOPMENT_GUIDE.md` | Versi `0.2`: selaraskan prasyarat (`Python 3.13.0`, Node v22.20.0, PostgreSQL 18.1), panduan setup CPU baseline `pip install -r requirements.txt`, dan peringatan konflik paket ganda. |
| `docs/IMPLEMENTATION_PLAN.md` | Selaraskan deskripsi F0.2–F0.4 dan status finalisasi F1. |
| `docs/TASK_CHECKLIST.md` | Perbarui catatan F0.2, F0.3, F0.4 (ditandai `[x]` sesuai verifikasi SHA-256 `buffalo_sc`), dan tautan laporan finalisasi pada F1.6. |
| `backend/requirements.txt` | Ditetapkan sebagai **baseline runtime CPU** yang bersih dan bebas konflik (`onnxruntime==1.32.0`, `opencv-python-headless==5.1.0.95`, `scikit-image==0.26.0`, `numpy==2.6.0`, beserta dependency transitif ORT). |
| `research/reports/f1-finalization.md` | Laporan ini (dipindahkan dari `docs/reports/` pada tahap repository hygiene). |

---

## 4. Audit & Status Dependensi (`backend/.venv` & `backend/requirements.txt`)

### 4.1 Audit Import Runtime `backend/app/cv/`
Seluruh modul di `backend/app/cv/` hanya mengimpor standard library Python serta 4 paket pihak ketiga:
- `numpy`
- `onnxruntime`
- `cv2` (`opencv-python-headless`)
- `skimage` (`scikit-image`)

**Tidak ada** impor `insightface`, `torch`, `ultralytics`, `fastapi`, atau library database di `backend/app/cv/`.

### 4.2 Temuan Konflik di `backend/.venv`
`pip check` melaporkan `No broken requirements found.`, **tetapi** terdapat dua pasang paket yang saling menimpa file namespace Python:

| Pasangan Konflik | Akar Penyebab (`pip show`) | Dampak Aktual |
|---|---|---|
| `onnxruntime==1.32.0` + `onnxruntime-gpu==1.32.0` | `insightface==2.2` mewajibkan `onnxruntime` (CPU), lalu `onnxruntime-gpu` juga terpasang. | Build CPU menimpa build GPU; `CUDAExecutionProvider` tidak muncul di `ort.get_available_providers()` (`['AzureExecutionProvider', 'CPUExecutionProvider']`). |
| `opencv-python==5.1.0.95` + `opencv-python-headless==5.1.0.95` | `insightface==2.2` mewajibkan `opencv-python`, sementara backend menargetkan `opencv-python-headless`. | Namespace `cv2` bertumpuk di site-packages. |

### 4.3 Konfigurasi Baseline CPU Stabil (`backend/requirements.txt`)
- Menggunakan **`onnxruntime==1.32.0`** (CPU) — bukan keduanya.
- Menggunakan **`opencv-python-headless==5.1.0.95`** — bukan keduanya.
- Menggunakan **`scikit-image==0.26.0`**, **`numpy==2.6.0`**, **`flatbuffers==26.12.11`**, **`packaging==26.4`**, **`protobuf==7.37.1`**.
- **Tidak ada perubahan destruktif dilakukan pada `backend/.venv`** (CUDA tidak dipasang, paket tidak dihapus) karena `insightface==2.2` saat ini masih dipakai oleh test verifikasi referensi (`test_alignment.py` dan `test_pipeline_integration.py`).

Opsi pembersihan setelah mendapat persetujuan (sebelum F2/deploy):
- **Opsi A (direkomendasikan untuk CPU-first bersih):** buat ulang `backend/.venv` hanya dari `backend/requirements.txt` + `pytest`, lalu pisahkan verifikasi `insightface` ke environment dev/verifikasi terpisah (atau jadikan opsional/di-skip bila tidak terpasang).
- **Opsi B (jika jalur GPU diaktifkan):** pasang `onnxruntime-gpu<1.27` yang cocok dengan CUDA 12.x + cuDNN, **tanpa** `insightface`/`onnxruntime` di venv runtime yang sama.

---

## 5. Hasil Pengujian Validasi

Perintah: `backend\.venv\Scripts\python.exe -m pytest backend\tests -v`  
Hasil: **`58 passed, 2 warnings in 6.79s`**

- `test_alignment.py`: 6 passed
- `test_detector.py`: 8 passed
- `test_interface.py`: 14 passed
- `test_matcher.py`: 10 passed
- `test_pipeline_integration.py`: 6 passed (verifikasi model ONNX nyata `det_500m.onnx` & `w600k_mbf.onnx` vs referensi `insightface`)
- `test_quality.py`: 14 passed

Kedua `FutureWarning` berasal dari internal `insightface/utils/face_align.py:23` (`estimate` deprecated di `scikit-image 0.26`), bukan dari kode FacePress.

---

## 6. Status Sinkronisasi Dokumentasi

| Dokumen | Status | Catatan |
|---|---|---|
| `docs/PROJECT_OVERVIEW.md` | ✅ Sinkron | Judul penelitian dipertahankan; catatan implementasi F1 ditambahkan |
| `docs/COMPUTER_VISION_DESIGN.md` | ✅ Sinkron | Mencerminkan SCRFD-500M_KPS + MobileFaceNet + 6 cek kualitas |
| `docs/SYSTEM_ARCHITECTURE.md` | ✅ Sinkron | AD-02/03/04/05, tabel teknologi, lisensi, dan diagram diperbarui |
| `CLAUDE.md` | ✅ Sinkron | Status F1 final & aturan impor runtime diperbarui |
| `README.md` | ✅ Sinkron | Judul dipertahankan; status dan ringkasan pipeline diperbarui |
| `docs/RESEARCH_METHODOLOGY.md` | ✅ Sinkron | RQ1 & catatan mAP diselaraskan |
| `docs/DEVELOPMENT_GUIDE.md` | ✅ Sinkron | Python 3.13.0 & baseline CPU `requirements.txt` |
| `docs/IMPLEMENTATION_PLAN.md` | ✅ Sinkron | F0.2–F0.4 & status F1 diperbarui |
| `docs/TASK_CHECKLIST.md` | ✅ Sinkron | F0.4 & F1.1–F1.6 tercatat terverifikasi |

Sisa penyebutan `YOLOv8` / `ArcFace` di dokumen hanya merujuk pada: (1) judul penelitian awal yang belum diubah tanpa persetujuan, (2) catatan transisi/perbandingan historis, (3) nama template geometri standar `ArcFace 112x112` atau kelas verifikasi referensi `ArcFaceONNX`, atau (4) larangan impor `ultralytics`.

---

## 7. Masalah yang Belum Terselesaikan

1. **Judul penelitian:** Masih tertulis *"...Menggunakan YOLOv8 dan ArcFace"* — menunggu keputusan pemilik proyek/pembimbing apakah akan direvisi atau dipertahankan dengan catatan implementasi.
2. **Konflik paket ganda di `backend/.venv`:** `onnxruntime` vs `onnxruntime-gpu` dan `opencv-python` vs `opencv-python-headless` (terdokumentasi di bagian 4.2; menunggu persetujuan strategi venv bersih sebelum diubah).
3. **Jalur GPU (`CUDAExecutionProvider`):** Belum aktif/diuji (F0.3 belum penuh). Baseline CPU sudah memenuhi target latensi awal (`p95 223,47 ms`).
4. **Kalibrasi threshold:** `T=0,40`, `M=0,05`, dan ambang kualitas masih bersifat sementara (`calibrated=False`) hingga pengumpulan dataset berpersetujuan dan evaluasi F8.2.
5. **Persetujuan institusi/etik (F0.5):** Belum diajukan; wajib selesai sebelum pengumpulan data wajah mahasiswa/relawan sesuai UU 27/2022 dan PP 33/2026.

---

## 8. Rekomendasi untuk Fase F2

1. **Setujui terlebih dahulu:** (a) apakah judul penelitian tetap atau diubah, dan (b) apakah `backend/.venv` dirapikan menjadi venv CPU-first murni sebelum memasang paket FastAPI/SQLAlchemy/Alembic.
2. **Mulai F2 (Backend Inti FastAPI)** dengan tetap menjaga pemisahan layer `api → services → repositories` dan `cv` (model dimuat sekali saat startup, satu worker Uvicorn, verifikasi SHA-256 wajib).
3. **Pisahkan file dev/test (`pytest`, `insightface`, `onnx`)** dari `backend/requirements.txt` saat F2 dimulai agar image/environment runtime tetap minimal.
4. **Pastikan PostgreSQL 18.1 siap diakses** (`facepress`, `facepress_demo`, `facepress_test`) sebelum migrasi Alembic F2.2.
5. **Jangan menyertakan model ONNX, foto wajah, atau embedding** di Git pada seluruh fase berikutnya.
