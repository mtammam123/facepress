# FacePress — Computer Vision Design

Versi 0.2 (sinkronisasi implementasi aktual F1) · 1 Januari 2027 · Acuan: SRS.md, SYSTEM_ARCHITECTURE.md

Tujuan: menetapkan pipeline pengenalan dan aturan keputusan sesuai implementasi F1 (`backend/app/cv/`). Semua angka ambang di sini adalah **nilai awal sementara** (`calibrated=false`), bukan hasil kalibrasi dataset evaluasi resmi.

## 1. Pipeline
```mermaid
flowchart LR
  I[Gambar] --> P[Preprocess] --> D[SCRFD-500M_KPS] --> N{Tepat 1 wajah?}
  N -->|ya| Q[Cek kualitas] --> L[Liveness opsional] --> A[Alignment 112x112] --> R[MobileFaceNet] --> E[Embedding 512-d, L2] --> C[Cosine similarity] --> K{Keputusan}
  N -->|tidak| X[NO_FACE / MULTIPLE_FACES]
```

## 2. Tahapan
**Deteksi (`SCRFD-500M_KPS` / `det_500m.onnx`).** Gambar di-*letterbox* (zero-padding top-left, rasio aspek terjaga) ke 640×640, RGB, normalisasi `(x − 127.5) / 128.0`, NCHW float32. Model mengeluarkan 9 tensor FPN (stride 8, 16, 32; 2 anchor/posisi: skor, jarak bbox, delta 5 landmark). Output di-decode dengan `distance2bbox` dan `distance2kps`, disaring dengan NMS greedy IoU (`iou_threshold=0.40`), lalu dipetakan kembali ke koordinat gambar asli.

**Jumlah wajah.** Wajah dihitung dari deteksi di atas `min_confidence` (`0.60`). Nol wajah → `NO_FACE`; lebih dari satu → `MULTIPLE_FACES` (ditolak, bukan dipilih yang terbesar).

**Cek kualitas (`FaceQualityChecker`, nilai awal sementara).**
| Pemeriksaan | Kode Error | Metode | Nilai awal |
|---|---|---|---|
| Jumlah wajah | `NO_FACE` / `MULTIPLE_FACES` | Hitung deteksi ≥ `min_confidence` | Tepat 1 (`≥ 0.60`) |
| Ukuran | `FACE_TOO_SMALL` | Lebar & tinggi kotak wajah | ≥ 112 px |
| Ketajaman | `IMAGE_BLURRY` | Variansi Laplacian pada crop grayscale `112×112` | ≥ 40,0 |
| Pencahayaan | `TOO_DARK` / `TOO_BRIGHT` | Rata-rata intensitas grayscale crop | 50–200 |
| Posisi | `FACE_OUT_OF_BOUNDS` | Margin bbox dari tepi frame | ≥ 2% dimensi frame |
| Landmark & pose | `MISSING_LANDMARKS` / `INVALID_LANDMARKS` / `EXTREME_POSE` | Validitas 5 titik, jarak mata, roll, proyeksi yaw hidung ke sumbu mata | Rasio mata ≥ 0,20; roll ≤ 25°; asimetri yaw ≤ 0,45 |

**Alignment (`FaceAligner`).** Transformasi *similarity* (`skimage.transform.SimilarityTransform`) dari 5 landmark ke template ArcFace 112×112: (38.2946, 51.6963), (73.5318, 51.5014), (56.0252, 71.7366), (41.5493, 92.3655), (70.7299, 92.2041). Fallback crop bounding box dinonaktifkan secara default (`allow_bbox_fallback=false`).

**Embedding (`MobileFaceNet@WebFace600K` / `w600k_mbf.onnx`).** RGB, `(x − 127.5) / 127.5`, NCHW float32 `112×112`; keluaran 512-d dinormalisasi L2. Telah diverifikasi terhadap `insightface.model_zoo.arcface_onnx.ArcFaceONNX` (cosine similarity > 0,99999).

## 3. Pencocokan dan Keputusan
Untuk embedding terenormalisasi, cosine similarity = dot product.

1. Galeri = mahasiswa **peserta kelas sesi aktif** yang punya registrasi aktif dengan `model_id` sama.
2. Skor mahasiswa = similarity **maksimum** dari sampelnya.
3. `s1` = skor tertinggi, `s2` = skor tertinggi mahasiswa lain.
4. Terima jika `s1 ≥ T` **dan** `s1 − s2 ≥ M`. Jika galeri hanya satu orang, margin dilewati.
5. Selain itu `UNKNOWN_FACE`; identitas kandidat tidak diungkap.

| Parameter | Nilai awal sementara |
|---|---|
| `T` (threshold) | 0,40 |
| `M` (margin) | 0,05 |

Keduanya ditetapkan ulang lewat kalibrasi (RESEARCH_METHODOLOGY.md). Selama `threshold_calibrated=false`, sistem hanya untuk development dan pengujian.

## 4. Registrasi
Lima sampel (depan, kiri, kanan, atas, bawah), masing-masing lolos kualitas. Validasi:
- **Konsistensi:** similarity tiap sampel terhadap sampel depan di atas ambang registrasi; jika tidak → `INCONSISTENT_SAMPLES`.
- **Registrasi ganda:** bandingkan dengan seluruh mahasiswa lain; bila ≥ `T` → `FACE_ALREADY_REGISTERED`, ditinjau admin.

## 5. Liveness (Tambahan, bukan MVP)
Usulan: *active challenge* toleh kiri/kanan dengan arah acak, diperiksa dari perubahan yaw pada beberapa frame, disertai pemeriksaan bahwa identitas tetap sama.

Keterbatasan: dapat menahan foto diam sederhana, tetapi **tidak** andal terhadap video yang meniru gerakan, foto yang dimanipulasi, atau topeng. Kedip mata tidak dipakai karena 5 landmark tidak cukup. Alternatif model anti-spoofing pasif baru dipertimbangkan setelah lisensinya diverifikasi.

## 6. Antarmuka Modul (`backend/app/cv`)
```text
SCRFDDetector.detect(image)                -> List[Detection]
FaceQualityChecker.check(detections, image)-> QualityResult
FaceAligner.align(image, detection)        -> ndarray[112, 112, 3]
MobileFaceNetRecognizer.extract(aligned)   -> FaceEmbedding[512]
FaceMatcher.identify(embedding, gallery)   -> IdentifyResult
```
Seluruh kontrak abstrak didefinisikan pada `interface.py` (`DetectorInterface`, `RecognizerInterface`). Modul `cv` tidak mengenal database, HTTP, atau entitas mahasiswa (galeri berupa `GalleryEntry` dengan ID buram dan tupel `FaceEmbedding`).

## 7. Runtime
- Baseline saat ini: **ONNX Runtime `CPUExecutionProvider`** (p95 end-to-end 223,5 ms, peak RSS 192 MiB pada uji awal F1.6). `CUDAExecutionProvider` bersifat opsional setelah konflik paket `onnxruntime`/`onnxruntime-gpu` dan kecocokan versi CUDA/cuDNN diselesaikan.
- Model sama untuk GPU dan CPU (AD-05). Mengganti model (`model_id`) mengharuskan registrasi ulang embedding.
- File model diverifikasi SHA-256 saat pemuatan; file tidak ada, korup, atau hash tidak cocok menimbulkan exception khusus (`ModelNotFoundError`, `ModelValidationError`, `ModelHashMismatchError`, `ModelLoadError`).
- Fine-tuning detector ditunda dan tidak termasuk lingkup MVP.
- Catatan lisensi: bobot `buffalo_sc` (`det_500m.onnx` dan `w600k_mbf.onnx`) berasal dari InsightFace Model Zoo dengan ketentuan **riset non-komersial saja**.

## 8. Keterbatasan
Kinerja dapat turun pada pencahayaan buruk, oklusi (masker, tangan), pose ekstrem, kemiripan kembar, dan perubahan penampilan. Besarnya belum diketahui dan diukur pada evaluasi.
