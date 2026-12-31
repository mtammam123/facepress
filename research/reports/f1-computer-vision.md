# FacePress — Laporan Implementasi Inti Computer Vision (F1)

Tanggal: 1 Januari 2027  
Lingkungan: Windows 11 (`10.0.26300`), Python `3.13.0` (`backend/.venv`), ONNX Runtime `1.32.0` (CPU)

---

## 1. Ringkasan Eksekutif

Seluruh komponen inti pipeline Computer Vision (F1.1–F1.6) telah diimplementasikan secara modular di `backend/app/cv/`, diverifikasi terhadap implementasi referensi resmi `insightface`, dan diuji menggunakan model resmi **SCRFD-500M_KPS** (`det_500m.onnx`) serta **MobileFaceNet@WebFace600K** (`w600k_mbf.onnx`).

| Subfase | Status | Bukti |
|---|---|---|
| F1.1 – Model Interface & SHA-256 | ✅ Selesai & teruji | `interface.py`, `model_utils.py`, `exceptions.py`, `config.py`, `test_interface.py` |
| F1.2 – Face Detector (SCRFD) | ✅ Selesai & teruji | `detector.py`, `test_detector.py`, cocok dengan referensi `SCRFD` pada 6 wajah `t1.jpg` |
| F1.3 – Face Quality Assessment | ✅ Selesai & teruji | `quality.py`, `test_quality.py` (jumlah wajah, ukuran, blur, kecerahan, posisi, landmark/pose) |
| F1.4 – Alignment & Recognition | ✅ Selesai & teruji | `alignment.py`, `recognizer.py`, `test_alignment.py`, cosine similarity > `0.99999` vs `ArcFaceONNX` |
| F1.5 – Face Matcher | ✅ Selesai & teruji | `matcher.py`, `test_matcher.py` (1:1 & 1:N dengan threshold `T` dan margin `M` sementara) |
| F1.6 – Benchmark & Evaluasi Awal | ✅ CPU/RAM terukur; ⚠️ GPU belum aktif | `backend/benchmark_cv.py` (50 run timed; `CUDAExecutionProvider` tidak aktif di venv saat ini) |

**Hasil test suite:** `58 passed, 2 warnings in 4.11s` (`pytest backend/tests -v`).

---

## 2. Catatan Ketidaksesuaian Dokumentasi vs Rekomendasi F0.4

> [!IMPORTANT]
> **Perlu persetujuan pemilik proyek / pembimbing sebelum memperbarui judul & metodologi proyek.**

| Aspek | Dokumentasi Awal (`PROJECT_OVERVIEW.md`, `COMPUTER_VISION_DESIGN.md`, `SYSTEM_ARCHITECTURE.md`, `CLAUDE.md`) | Keputusan F0.4 (`research/reports/f04-model-selection.md`) & Implementasi F1 |
|---|---|---|
| Judul Proyek | *Sistem Presensi Mahasiswa Berbasis Pengenalan Wajah Menggunakan **YOLOv8 dan ArcFace*** | Belum diubah — menunggu persetujuan |
| Face Detection | **YOLOv8n-face** (GPL-3.0 / AGPL-3.0 pada Ultralytics) | **SCRFD-500M_KPS** (`det_500m.onnx`, InsightFace Model Zoo) |
| Face Recognition | **ArcFace ResNet50 (`w600k_r50`)** | **MobileFaceNet@WebFace600K** (`w600k_mbf.onnx`, InsightFace Model Zoo) |
| Versi Python | Python 3.12 (`DEVELOPMENT_GUIDE.md`) | Python 3.13.0 (`backend/.venv`) |

Dokumen awal proyek **tidak diubah diam-diam**. Pemilik proyek perlu menyetujui secara resmi apakah judul, metodologi penelitian, AD-02, dan AD-03 diperbarui mengikuti SCRFD-500M_KPS + MobileFaceNet@WebFace600K, atau tetap mempertahankan model lama.

---

## 3. Verifikasi Model, Sumber, Lisensi, dan SHA-256

### 3.1 Arsip Model Resmi
- **Sumber resmi:** `https://github.com/deepinsight/insightface/releases/download/model-zoo/buffalo_sc.zip` (juga dirujuk langsung di `insightface/utils/storage.py`).
- **Ukuran arsip:** `14.969.382` byte (~14,28 MiB).
- **SHA-256 arsip terverifikasi:** `57d31b56b6ffa911c8a73cfc1707c73cab76efe7f13b675a05223bf42de47c72` (cocok 100% dengan rilis resmi GitHub InsightFace Model Zoo).
- **Lokasi penyimpanan lokal:** `backend/models/` (diabaikan oleh `.gitignore`; **tidak masuk Git**).

### 3.2 Spesifikasi ONNX File
| File | Model | Ukuran | SHA-256 | Opset / IR | Input | Output |
|---|---|---:|---|---|---|---|
| `det_500m.onnx` | SCRFD-500M_KPS | 2.524.817 B | `5e4447f50245bbd7966bd6c0fa52938c61474a04ec7def48753668a9d8b4ea3a` | opset 11 / IR 6 | `input.1`: `[1, 3, '?', '?']` float32, RGB `(x-127.5)/128.0` | 9 tensor (3 stride: 8, 16, 32; scores `[N,1]`, bbox `[N,4]`, kps `[N,10]`, 2 anchor/posisi) |
| `w600k_mbf.onnx` | MobileFaceNet@WebFace600K | 13.616.099 B | `9cc6e4a75f0e2bf0b1aed94578f144d15175f357bdc05e815e5c4a02b319eb4f` | opset 11 / IR 6 | `input.1`: `['None', 3, 112, 112]` float32, RGB `(x-127.5)/127.5` | `516`: `[1, 512]` float32 (L2-normalized di aplikasi) |

### 3.3 Lisensi
- **Kode library InsightFace:** MIT License.
- **Bobot model pretrained (`buffalo_sc`: `det_500m.onnx`, `w600k_mbf.onnx`):** **Non-commercial research only** (hanya untuk riset/prototype akademik non-komersial; penggunaan pilot operasional atau komersial memerlukan lisensi resmi dari InsightFace).
- Tidak ada bobot model, foto wajah pribadi, atau embedding wajah yang di-commit ke repository.

---

## 4. Rincian Implementasi per Subfase

### F1.1 – Model Interface & Validasi (`exceptions.py`, `config.py`, `model_utils.py`, `interface.py`)
- Hierarki exception eksplisit: `CVError`, `ModelNotFoundError`, `ModelValidationError`, `ModelHashMismatchError`, `ModelLoadError`, `InvalidImageError`, `AlignmentError`, `EmbeddingDimensionError`.
- Validasi terpusat pada `model_utils.py` (menghapus duplikasi `_sha256` yang sebelumnya ada di `detector.py` dan `recognizer.py`): cek eksistensi, tipe file reguler, ekstensi `.onnx`, ukuran > 0, format SHA-256 (64 char hex), kecocokan digest SHA-256, dan logging provider aktif saat fallback.
- Pemisahan konfigurasi parameter model dan threshold di `config.py` (`ModelSpec`, `DetectorConfig`, `QualityConfig`, `AlignmentConfig`, `RecognizerConfig`, `MatcherConfig`).
- Antarmuka abstrak `DetectorInterface` dan `RecognizerInterface` serta dataclass kontrak (`Detection`, `FaceEmbedding`, `MatchResult`, `GalleryEntry`, `IdentifyResult`) yang terisolasi dari database, HTTP, maupun data mahasiswa.

### F1.2 – Face Detector (`detector.py`)
- **Perbaikan bug kritis dari draf awal:** draf sebelumnya mengasumsikan SCRFD hanya memiliki 3 output tensor yang sudah di-decode dan memanggil `cv2.dnn.NMSBoxes` dengan format `[x1, y1, x2, y2]` (seharusnya `[x, y, w, h]`).
- Implementasi baru mendukung decoding resmi multi-stride FPN SCRFD (6, 9, 10, atau 15 output tensor; rank 2 unbatched maupun rank 3 batched) menggunakan `anchor_centers`, `distance2bbox`, dan `distance2kps` dengan perkalian stride.
- Preprocessing letterbox zero-padding top-left (mempertahankan aspect ratio) selaras dengan `SCRFD._detect_candidates`, pemetaan koordinat balik ke ukuran asli gambar, dan clipping ke batas `[0, W] x [0, H]`.
- NMS greedy berbasis IoU diimplementasikan langsung pada format `[x1, y1, x2, y2]`.
- **Verifikasi referensi:** pada `t1.jpg`, mendeteksi tepat **6 wajah** yang cocok dengan `insightface.model_zoo.scrfd.SCRFD` dalam toleransi `atol=1e-2` (bbox & landmark) dan `< 1e-4` (confidence).

### F1.3 – Face Quality Assessment (`quality.py`)
- Mengganti stub `_compute_blur` menjadi pemeriksaan nyata penuh pada citra BGR:
  1. **Jumlah wajah** (`NO_FACE`, `MULTIPLE_FACES`, filter `min_confidence`).
  2. **Ukuran wajah** (`FACE_TOO_SMALL`, default min `112x112` px).
  3. **Blur** (`IMAGE_BLURRY`, variansi Laplacian pada crop grayscale resize `112x112`).
  4. **Pencahayaan** (`TOO_DARK`, `TOO_BRIGHT`, rata-rata grayscale `50–200`).
  5. **Posisi wajah** (`FACE_OUT_OF_BOUNDS`, margin tepi minimum `2%` dimensi frame).
  6. **Kualitas landmark & pose** (`MISSING_LANDMARKS`, `INVALID_LANDMARKS`, `EXTREME_POSE`): finite, dalam frame, urutan mata kiri/kanan, susunan vertikal mata–hidung–mulut, rasio jarak antar mata, sudut roll, dan proyeksi yaw hidung terhadap sumbu mata.
- Semua ambang kualitas bersifat **nilai awal sementara** dan dapat dikonfigurasi melalui `QualityConfig`.

### F1.4 – Face Alignment & Recognition (`alignment.py`, `recognizer.py`)
- `FaceAligner` memakai `skimage.transform.SimilarityTransform` (prioritas `from_estimate` agar tanpa warning pada scikit-image 0.26+) ke template standar ArcFace `112x112`. Fallback crop bbox dinonaktifkan secara default (`allow_bbox_fallback=False`) agar kegagalan landmark tidak tersembunyi.
- **Verifikasi referensi alignment:** output piksel identik (`assert_array_equal`) dengan `insightface.utils.face_align.norm_crop`.
- `MobileFaceNetRecognizer` memvalidasi input NCHW `(batch, 3, 112, 112)` dan output `512`-d, menerapkan normalisasi `(x - 127.5) / 127.5` RGB, lalu L2-normalisasi dengan pengecekan finite & zero-norm.
- **Verifikasi referensi embedding:** cosine similarity > `0.99999` terhadap `insightface.model_zoo.arcface_onnx.ArcFaceONNX`.

### F1.5 – Face Matcher (`matcher.py`)
- Terpisah penuh dari detector, recognizer, database, dan API.
- Menyediakan pencocokan 1:1 (`match_single`, `match`, `find_best_match`) dan identifikasi 1:N (`identify`) menggunakan galeri ID buram multi-sampel.
- Menerapkan aturan `docs/COMPUTER_VISION_DESIGN.md`: skor identitas = similarity maksimum dari sampelnya; diterima (`MATCHED`) bila `s1 >= T` dan (galeri hanya 1 identitas atau `s1 - s2 >= M`); selain itu `UNKNOWN_FACE` dengan `identity_id=None` (tidak membocorkan kandidat).
- Memvalidasi kesesuaian `model_id` agar embedding antar model berbeda tidak dapat dibandingkan (AD-05).
- **Status threshold awal:** `T = 0.40`, `M = 0.05` (sumber: `docs/COMPUTER_VISION_DESIGN.md` bagian 3) ditandai eksplisit dengan `calibrated=False` sebagai **nilai sementara** yang wajib dikalibrasi pada F8.2.

---

## 5. Dependensi yang Digunakan (`backend/.venv`)

Runtime inti CV:
- `numpy==2.6.0`
- `onnxruntime-gpu==1.32.0` (**catatan masalah:** `onnxruntime==1.32.0` CPU juga terpasang sehingga menimpa binary GPU — lihat bagian 8)
- `opencv-python-headless==5.1.0.95` (catatan: `opencv-python==5.1.0.95` juga terpasang di venv)
- `scikit-image==0.26.0` (untuk `SimilarityTransform`)
- `pytest==9.2.0` (testing)
- `insightface==2.2` & `onnx==1.24.0` (hanya dipakai untuk verifikasi referensi & inspeksi skema ONNX saat pengujian, **tidak** diimpor oleh kode runtime `backend/app/cv/`)

Catatan: `backend/requirements.txt` tidak diubah secara sepihak karena paket `onnxruntime`/`onnxruntime-gpu` dan `opencv-python`/`opencv-python-headless` ganda di venv perlu dibersihkan terlebih dahulu.

---

## 6. Hasil Pengujian

Perintah: `backend\.venv\Scripts\python.exe -m pytest backend\tests -v`  
Hasil: **`58 passed, 2 warnings in 4.11s`**

| Suite | Jumlah Tes | Hasil |
|---|---:|---|
| `test_interface.py` (F1.1: dataclass, SHA-256, missing/dir/ext/empty/corrupt/hash mismatch, config) | 14 | ✅ Lulus |
| `test_detector.py` (F1.2: letterbox, `distance2bbox`, `distance2kps`, NMS, missing model) | 8 | ✅ Lulus |
| `test_quality.py` (F1.3: semua 10 kode kesalahan kualitas & shape-only check) | 14 | ✅ Lulus |
| `test_alignment.py` (F1.4: output size, exact match vs `norm_crop`, landmark invalid/fallback) | 6 | ✅ Lulus |
| `test_matcher.py` (F1.5: cosine, zero-vector, dim mismatch, threshold, margin, single/empty/model_id) | 10 | ✅ Lulus |
| `test_pipeline_integration.py` (model ONNX nyata vs referensi InsightFace & pipeline end-to-end) | 6 | ✅ Lulus |

Kedua warning berasal dari internal `insightface/utils/face_align.py:23` (`FutureWarning: estimate is deprecated` di `scikit-image 0.26`), bukan dari kode FacePress.

Gambar uji yang digunakan berasal langsung dari sampel legal bawaan paket `insightface` (`Tom_Hanks_54745.png` dan `t1.jpg`) tanpa menyalin atau meng-commit foto wajah ke repository.

---

## 7. Hasil Benchmark Aktual (F1.6)

Perintah: `backend\.venv\Scripts\python.exe backend\benchmark_cv.py`  
Konfigurasi: 5 warmup run, 50 timed run, citra tunggal `640x480` (berisi `Tom_Hanks_54745.png` di tengah canvas netral), galeri sintetis 50 identitas × 5 sampel = 250 vektor (khusus ukur latensi 1:N, bukan akurasi).

### 7.1 Sistem & Pemuatan Model
- CPU logical cores: `12`
- `det_500m.onnx`: `76,97 ms` (provider aktif: `['CPUExecutionProvider']`)
- `w600k_mbf.onnx`: `180,38 ms` (provider aktif: `['CPUExecutionProvider']`)

### 7.2 Latensi Inferensi CPU
| Tahap | Run | Avg (ms) | Min (ms) | p50 (ms) | p95 (ms) | Max (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Detect (`640x640`, SCRFD-500M) | 50 | 87,251 | 26,543 | 85,111 | 140,791 | 169,789 |
| Quality Check | 50 | 1,099 | 0,719 | 0,784 | 2,146 | 6,430 |
| Alignment (`112x112`) | 50 | 1,161 | 0,678 | 0,756 | 1,573 | 15,137 |
| Recognize (`512`-d, MobileFaceNet) | 50 | 48,939 | 14,005 | 47,031 | 90,287 | 111,398 |
| Match 1:N (50 ID, 250 vektor) | 50 | 13,727 | 7,033 | 9,088 | 37,113 | 46,517 |
| **End-to-End** | **50** | **152,183** | **78,272** | **144,242** | **223,474** | **287,655** |

Perbandingan terhadap target desain `NFR-02` (CPU p95 ≤ `3000 ms`): **223,474 ms** (memenuhi target awal dengan margin besar pada pengujian satu wajah lokal).

### 7.3 Penggunaan RAM Proses (Working Set / RSS)
| Kondisi | RSS (MiB) | Peak RSS (MiB) |
|---|---:|---:|
| Sebelum pemuatan model | 60,99 | 60,99 |
| Setelah load + warmup kedua model | 109,28 | 109,28 |
| Setelah 50 run benchmark end-to-end | 181,54 | 192,00 |

Perbandingan terhadap target desain `NFR-06` (RSS ≤ `3 GB`): **192,00 MiB** peak (jauh di bawah batas).

### 7.4 GPU dan VRAM
- Perangkat terdeteksi (`nvidia-smi`): `NVIDIA GeForce RTX 2050`, Driver `572.42`, Total VRAM `4096 MiB`, Used `971 MiB`, Free `2994 MiB` (penggunaan sistem/idle, bukan beban inference ONNX Runtime).
- **Status benchmark GPU:** **Belum diuji.** `ort.get_available_providers()` saat ini hanya mengembalikan `['AzureExecutionProvider', 'CPUExecutionProvider']` — `CUDAExecutionProvider` tidak tersedia.

### 7.5 Sanity Check Fungsional
- Citra 1 wajah (`Tom_Hanks_54745.png` pada canvas `640x480`): terdeteksi 1 wajah, lolos kualitas (`blur=412,38`, `brightness=121,45`), embedding `512`-d, norma L2 `1,0`.
- Sampel identitas sama (horizontal flip): cosine similarity `0,948451` → `MATCHED`.
- Wajah berbeda (`t1.jpg` wajah #0): cosine similarity `0,137064` → `UNKNOWN_FACE`.
- Citra banyak wajah (`t1.jpg`): terdeteksi 6 wajah → ditolak dengan kode `MULTIPLE_FACES`.

> **Penting:** Angka sanity check di atas **bukan** metrik akurasi penelitian (FAR/FRR/TAR/ROC/mAP/FPIR). Evaluasi akurasi ilmiah baru dapat dihitung pada Fase F8 menggunakan dataset berpersetujuan.

---

## 8. Kendala yang Belum Terselesaikan

1. **Duplikasi paket `onnxruntime` & `onnxruntime-gpu` (dan `opencv-python` & `opencv-python-headless`) di `backend/.venv`:**
   - Pemasangan `onnxruntime==1.32.0` (CPU) menimpa file milik `onnxruntime-gpu==1.32.0`, sehingga `CUDAExecutionProvider` hilang dari `get_available_providers()`.
   - Selain itu, seperti dicatat di F0.3, `onnxruntime-gpu 1.32.0` menuntut CUDA 13.x + cuDNN 9.x, sementara driver sistem saat ini (`572.42`) mendukung CUDA 12.8 tanpa toolkit lengkap.
   - **Solusi yang direkomendasikan:** Uninstall kedua paket, lalu pasang hanya salah satu (`onnxruntime-gpu<1.27` + CUDA 12.x/cuDNN bila ingin jalur GPU, atau `onnxruntime` saja bila CPU-first). Demikian pula pilih hanya `opencv-python-headless`.
2. **Ketidaksesuaian judul/metodologi proyek dengan keputusan F0.4:** menunggu persetujuan tertulis pemilik proyek/pembimbing (lihat bagian 2).
3. **Threshold belum terkalibrasi:** `T=0.40`, `M=0.05`, serta ambang blur/kecerahan/pose adalah nilai awal sementara dan wajib dikalibrasi pada F8.2.
4. **Persetujuan data biometrik (UU 27/2022 & PP 33/2026):** belum ada dataset mahasiswa/relawan berpersetujuan; pengujian F1 hanya memakai sampel bawaan paket `insightface` secara lokal.
5. **Status file `docs.rar` dan folder `qc` di root repository:** bukan bagian dari F1 dan sengaja tidak diubah atau di-commit.

---

## 9. Rekomendasi Fase Berikutnya

1. **Konfirmasi keputusan model:** setujui secara resmi apakah dokumentasi utama (`PROJECT_OVERVIEW.md`, `SYSTEM_ARCHITECTURE.md`, `COMPUTER_VISION_DESIGN.md`) diperbarui ke SCRFD-500M_KPS + MobileFaceNet@WebFace600K.
2. **Rapikan `backend/.venv` & `backend/requirements.txt`:** hapus duplikasi `onnxruntime`/`onnxruntime-gpu` dan `opencv-python`/`opencv-python-headless`; uji ulang GPU bila CUDA 12.x/13.x disiapkan.
3. **Lanjutkan ke F2 (Backend Inti FastAPI)** setelah persetujuan dokumentasi & keputusan model selesai, sambil tetap memisahkan `cv` dari layer `api`/`services`/`repositories`.
4. **Ajukan persetujuan etik/institusi (F0.5)** sebelum pengumpulan data relawan untuk kalibrasi threshold (F8.2).
