# FacePress — Laporan Pemilihan Model (F0.4)

Tanggal: 31 Desember 2026  
Verifikasi oleh: Cline  
Status: **Rekomendasi saja — belum ada model yang diunduh.**  
Perangkat target: Windows 11, RTX 2050 4 GB VRAM, RAM 8 GB, Python 3.13, ONNX Runtime 1.32.0

---

## 1. Ringkasan Rekomendasi

| Area | Model Direkomendasikan | Alasan |
|------|----------------------|--------|
| Face Detection | **SCRFD-500M_KPS** (InsightFace) | Ringan (0.57M params), mendukung 5 landmarks, kompatibel CPU-first, cocok untuk RTX 2050 4 GB |
| Face Recognition | **MobileFaceNet@WebFace600K** (InsightFace) | Sangat ringan (13MB), akurasi LFW 99.70, cocok untuk perangkat terbatas |

Kombinasi alternatif jika akurasi prioritas: SCRFD-10GF + ResNet50@WebFace600K (w600k_r50).

---
## 2. Kandidat Face Detection

### 2.1 SCRFD-500M_KPS (InsightFace Model Zoo)

| Atribut | Nilai |
|---------|-------|
| Nama model | SCRFD-500M_KPS |
| Arsitektur | SCRFD (Soft NMS Face Detector) |
| Sumber resmi | https://github.com/deepinsight/insightface (model_zoo) |
| URL unduhan | GDrive link di model zoo |
| Lisensi kode | MIT License (InsightFace Python library) |
| Lisensi weights | **Non-commercial research only** |
| Ukuran file | ~2.3 MB (0.57M params) |
| Input shape | Auto: 128×128 + 640×640 (dinamis) |
| Output shape | Bounding boxes + 5 facial keypoints |
| Format yang tersedia | .pth (PyTorch), ONNX via konversi |
| Kebutuhan RAM | Rendah |
| Kebutuhan VRAM | Rendah |
| Kompatibilitas Python 3.13 + ONNX Runtime | Perlu konversi ke ONNX |
| SHA-256 | Belum tersedia |

### 2.2 YOLOv8n-face (akanametov/yolo-face)

| Atribut | Nilai |
|---------|-------|
| Nama model | yolov8n-face.pt |
| Arsitektur | YOLOv8 Nano (fork dari ultralytics/ultralytics) |
| Sumber resmi | https://github.com/akanametov/yolo-face |
| URL unduhan | https://github.com/akanametov/yolo-face/releases/tag/1.0.0 |
| Lisensi kode | **GPL-3.0** |
| Lisensi weights | Tidak disebutkan secara terpisah |
| Ukuran file | ~6 MB (estimasi) |
| Input shape | 640×640 (dinamis) |
| Output shape | Bounding boxes + 5 facial landmarks |
| Format yang tersedia | .pt (PyTorch), ONNX via export |
| Kebutuhan RAM | Rendah |
| Kebutuhan VRAM | Rendah |
| Kompatibilitas Python 3.13 + ONNX Runtime | Perlu konversi ke ONNX |
| SHA-256 | Belum tersedia |
## 3. Kandidat Face Recognition

### 3.1 MobileFaceNet@WebFace600K (InsightFace buffalo_s/sc)

| Atribut | Nilai |
|---------|-------|
| Nama model | MobileFaceNet@WebFace600K |
| Arsitektur | MobileFaceNet (backbone ringan untuk face recognition) |
| Sumber resmi | https://github.com/deepinsight/insightface (model_zoo) |
| URL unduhan | GDrive link di model zoo |
| Lisensi kode | MIT License (InsightFace Python library) |
| Lisensi weights | **Non-commercial research only** |
| Ukuran file | 13 MB |
| Input shape | 112×112 |
| Output shape | Embedding 512 dimensi |
| Format yang tersedia | ONNX (via model zoo / insightface Python package) |
| Kebutuhan RAM | Sangat rendah |
| Kebutuhan VRAM | Sangat rendah |
| Kompatibilitas Python 3.13 + ONNX Runtime | ✅ Langsung kompatibel (ONNX) |
| SHA-256 | Belum tersedia |

Akurasi (dari model zoo):
- LFW: 99.70
- CFP-FP: 98.00
- AgeDB-30: 96.58
- IJB-C(E4): 95.02
- MR-ALL: 71.87

### 3.2 w600k_r50 / ResNet50@WebFace600K (InsightFace buffalo_l/m)

| Atribut | Nilai |
|---------|-------|
| Nama model | ResNet50@WebFace600K (disebut w600k_r50 dalam roadmap) |
| Arsitektur | ResNet-50 (ArcFace) |
| Sumber resmi | https://github.com/deepinsight/insightface (model_zoo) |
| URL unduhan | GDrive link di model zoo |
| Lisensi kode | MIT License (InsightFace Python library) |
| Lisensi weights | **Non-commercial research only** |
| Ukuran file | ~25 MB (estimasi ResNet50) |
| Input shape | 112×112 |
| Output shape | Embedding 512 dimensi |
| Format yang tersedia | ONNX (via model zoo / insightface Python package) |
| Kebutuhan RAM | Sedang |
| Kebutuhan VRAM | Sedang |
| Kompatibilitas Python 3.13 + ONNX Runtime | ✅ Langsung kompatibel (ONNX) |
| SHA-256 | Belum tersedia |

Akurasi (dari model zoo):
- LFW: 99.80
- CFP-FP: 99.33
- AgeDB-30: 98.23
- IJB-C(E4): 97.25
- MR-ALL: 90.57

---
## 4. Perbandingan Kelebihan dan Kekurangan

### Face Detection

| Model | Kelebihan | Kekurangan |
|-------|-----------|------------|
| SCRFD-500M_KPS | Sangat ringan, support 5 landmarks, dirancang untuk face detection, ONNX-ready | Perlu konversi dari .pth, lisensi non-commercial |
| YOLOv8n-face | Populer, dokumentasi lengkap, support landmarks, mudah dikonversi ke ONNX | **Lisensi GPL-3.0** (terbuka paksa untuk kode turunan), ukuran lebih besar |

### Face Recognition

| Model | Kelebihan | Kekurangan |
|-------|-----------|------------|
| MobileFaceNet@WebFace600K | **Sangat ringan (13 MB)**, akurasi LFW 99.70 (cukup baik), cocok untuk CPU-first dan GPU terbatas | Akurasi MR-ALL lebih rendah (71.87) dibanding ResNet50 |
| w600k_r50 (ResNet50) | Akurasi lebih tinggi (LFW 99.80, MR-ALL 90.57), lebih stabil untuk berbagai demografi | Ukuran lebih besar (~25 MB), memori lebih banyak |

## 5. Analisis Lisensi

| Komponen | Lisensi | Implikasi untuk FacePress |
|----------|---------|---------------------------|
| InsightFace Python library code | MIT | Boleh digunakan, dimodifikasi, dan didistribusikan |
| InsightFace pretrained weights | **Non-commercial research only** | Hanya untuk riset akademis non-komersial. FacePress adalah prototype akademik — sesuai. Tidak boleh untuk komersial. |
| YOLOv8 (akanametov/yolo-face) code | **GPL-3.0** | Jika digunakan, kode turunan harus juga GPL-3.0 (copyleft). Tidak ideal untuk proyek yang mungkin ingin lisensi lain. |
| YOLOv8 weights | Tidak jelas | Risiko lisensi tidak jelas untuk weights. |

**Kesimpulan lisensi:** InsightFace (MIT code + non-commercial weights) lebih sesuai untuk prototype akademik FacePress. YOLOv8 GPL-3.0 membawa kewajiban copyleft yang kurang diinginkan.

## 6. Analisis Kompatibilitas Perangkat (RTX 2050 4 GB, RAM 8 GB, CPU-first)

| Model | Estimasi VRAM Inference | Estimasi RAM | Cocok untuk RTX 2050 4 GB? | Cocok untuk CPU-first? |
|-------|----------------------|--------------|---------------------------|------------------------|
| SCRFD-500M_KPS | < 500 MB | < 1 GB | ✅ Sangat cocok | ✅ Sangat cocok |
| YOLOv8n-face | < 800 MB | < 1 GB | ✅ Cocok | ✅ Cocok |
| MobileFaceNet@WebFace600K | < 300 MB | < 500 MB | ✅ Sangat cocok | ✅ Sangat cocok |
| w600k_r50 (ResNet50) | < 800 MB | < 1 GB | ✅ Cocok | ✅ Cocok (lebih lambat) |

**Total estimasi (kombinasi rekomendasi):** < 1 GB VRAM, < 2 GB RAM — aman untuk RTX 2050 4 GB dan RAM 8 GB.

## 7. Rekomendasi Kombinasi Model Terbaik

### Rekomendasi Utama (Prioritas CPU-first, perangkat terbatas)

| Area | Model | Alasan |
|------|-------|--------|
| Face Detection | **SCRFD-500M_KPS** | Ringan, support 5 landmarks untuk alignment, cocok untuk CPU dan GPU terbatas |
| Face Recognition | **MobileFaceNet@WebFace600K** | Sangat ringan (13 MB), akurasi LFW 99.70 cukup baik untuk prototype akademik |

**Total ukuran:** ~15 MB  
**Total estimasi memori:** < 1 GB VRAM, < 2 GB RAM

### Rekomendasi Alternatif (Jika Akurasi Prioritas)

| Area | Model | Alasan |
|------|-------|--------|
| Face Detection | **SCRFD-10GF** | Akurasi deteksi lebih tinggi, tapi lebih berat (3.86M params) |
| Face Recognition | **w600k_r50 (ResNet50@WebFace600K)** | Akurasi recognition lebih tinggi (LFW 99.80, MR-ALL 90.57) |

## 8. Rekomendasi Model Paling Realistik untuk RAM 8 GB dan RTX 2050 4 GB

**Kombinasi: SCRFD-500M_KPS + MobileFaceNet@WebFace600K**

Alasan:
1. Total ukuran model hanya ~15 MB (muat dengan mudah di memori)
2. Estimasi penggunaan VRAM < 1 GB (tersisa ~3 GB untuk overlay sistem dan ONNX Runtime overhead)
3. Estimasi penggunaan RAM < 2 GB (tersisa ~6 GB untuk OS dan aplikasi lain)
4. Kedua model mendukung ONNX secara langsung atau melalui konversi sederhana
5. Kedua model sudah termasuk 5 facial landmarks (untuk alignment ArcFace)
6. Lisensi non-commercial research sesuai dengan status prototype akademik FacePress

---
## 9. Rencana Pengujian Model pada Fase Berikutnya (F1)

| Tahap | Aktivitas | Kriterial Sukses |
|-------|-----------|------------------|
| F1.1 | Antarmuka model dan verifikasi hash (SHA-256) | File model cocok dengan hash yang tercatat |
| F1.2 | Detector: letterbox, decode, NMS, landmark | Output cocok dengan implementasi referensi pada gambar uji |
| F1.3 | Cek kualitas dan jumlah wajah | Tiap kode kesalahan teruji (tidak ada wajah, lebih dari satu wajah, dll.) |
| F1.4 | Alignment dan recognizer | Embedding cocok dengan referensi dalam toleransi |
| F1.5 | Matcher (T, M) | Tes kasus batas lulus |
| F1.6 | Skrip benchmark awal | Latensi, RSS, VRAM terukur |

**Catatan:** Sebelum pengujian F1, perlu:
1. Persetujuan pemilik proyek untuk mengunduh model
2. Verifikasi lisensi model (non-commercial research)
3. Konversi model ke format ONNX (jika diperlukan)
4. Catat SHA-256 setiap file weight untuk integritas

## 10. File yang Direncanakan

| File | Status | Keterangan |
|------|--------|------------|
| `backend/models/` | Dibuat (kosong) | Tempat menyimpan model weights (tidak di-commit via .gitignore) |
| `research/reports/f04-model-selection.md` | Dibuat | Laporan ini |
| `backend/models/scrfd_500m_kps.onnx` | Belum dibuat | Akan diunduh setelah persetujuan |
| `backend/models/mobilefacenet_webface600k.onnx` | Belum dibuat | Akan diunduh setelah persetujuan |

**.gitignore:** Sudah mencakup `models/`, `*.onnx`, `*.pt`, `*.pth` — tidak perlu perubahan.

## 11. Batasan dan Catatan

- **Tidak ada model yang diundugh** selama tugas F0.4 ini.
- Semua informasi ukuran dan akurasi berdasarkan dokumentasi resmi dari repositori model.
- SHA-256 akan dicatat setelah model diunduh (pada fase berikutnya, dengan persetujuan).
- Model hanya untuk prototype akademik non-komersial sesuai lisensi InsightFace.
- GPU (CUDA) masih dalam tahap investigasi; prioritas F0.4 adalah kompatibilitas CPU.

---

**Langkah selanjutnya:** Tunggu persetujuan pemilik proyek untuk mengunduh model dan melanjutkan ke F1 (Inti CV).
---