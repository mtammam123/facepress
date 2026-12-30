# FacePress — Computer Vision Design

Versi 0.1 · Acuan: SRS.md, SYSTEM_ARCHITECTURE.md

Tujuan: menetapkan pipeline pengenalan dan aturan keputusan. Semua angka ambang di sini adalah **nilai awal sementara**, bukan hasil kalibrasi atau pengujian.

## 1. Pipeline
```mermaid
flowchart LR
  I[Gambar] --> P[Preprocess] --> Y[YOLOv8n-face] --> N{Tepat 1 wajah?}
  N -->|ya| Q[Cek kualitas] --> L[Liveness opsional] --> A[Alignment 112x112] --> R[ArcFace] --> E[Embedding 512-d, L2] --> C[Cosine similarity] --> K{Keputusan}
  N -->|tidak| X[NO_FACE / MULTIPLE_FACES]
```

## 2. Tahapan
**Deteksi (YOLOv8n-face).** Gambar di-*letterbox* ke 640×640, RGB, skala 0–1. Keluaran: kotak, skor, 5 landmark (dua mata, hidung, dua sudut mulut). Lakukan NMS lalu petakan koordinat ke ukuran asli. Bentuk output bergantung pada ekspor ONNX, jadi diverifikasi pada Fase 1.

**Jumlah wajah.** Wajah dihitung dari deteksi di atas ambang skor. Lebih dari satu → ditolak, bukan dipilih yang terbesar.

**Cek kualitas.**
| Pemeriksaan | Metode | Nilai awal |
|---|---|---|
| Skor deteksi | skor YOLO | ≥ 0,6 |
| Ukuran | lebar kotak wajah | ≥ 112 px |
| Ketajaman | variansi Laplacian pada crop yang diubah ke ukuran tetap | dikalibrasi Fase 1 |
| Pencahayaan | rata-rata kecerahan | 50–200 |
| Pose | perkiraan yaw/pitch/roll dari 5 landmark | frontal untuk presensi; rentang per pose saat registrasi |

**Alignment.** Transformasi *similarity* dari 5 landmark ke template ArcFace 112×112: (38.29, 51.70), (73.53, 51.50), (56.03, 71.74), (41.55, 92.37), (70.73, 92.20).

**Embedding (ArcFace `w600k_r50`).** RGB, `(x − 127.5) / 127.5`, NCHW; keluaran 512-d dinormalisasi L2. Praproses diverifikasi terhadap implementasi referensi InsightFace pada Fase 1.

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

## 6. Antarmuka Modul
```text
Detector.detect(image)        -> [Face(box, score, landmarks)]
QualityChecker.check(image, face) -> QualityResult
LivenessChecker.check(frames) -> LivenessResult
Recognizer.embed(aligned)     -> vector[512]
Matcher.match(vector, gallery, T, M) -> Decision
```
Modul `cv` tidak mengenal database, HTTP, atau mahasiswa (galeri berupa pasangan ID buram dan vektor).

## 7. Runtime
- ONNX Runtime dengan `CUDAExecutionProvider` lalu `CPUExecutionProvider`; provider aktif dicatat di log dan `/health`.
- Model sama untuk GPU dan CPU (AD-05). Kesetaraan `.pt`↔`.onnx` dan CPU↔GPU diuji.
- File model diverifikasi SHA-256 saat start; tidak cocok → `MODEL_UNAVAILABLE`.
- Fine-tuning YOLOv8 ditunda. Bila diputuskan: YOLOv8n, batch kecil, lisensi dataset diperiksa dulu.

## 8. Keterbatasan
Kinerja dapat turun pada pencahayaan buruk, oklusi (masker, tangan), pose ekstrem, kemiripan kembar, dan perubahan penampilan. Besarnya belum diketahui dan diukur pada evaluasi.
