# FacePress — System Architecture

Versi 0.3 (sinkronisasi implementasi aktual F1) · 1 Januari 2027 · Acuan: SRS.md

## 1. Keputusan Arsitektur
| ID | Keputusan | Alasan | Konsekuensi |
|---|---|---|---|
| AD-01 | Modular monolith FastAPI | Sederhana dan hemat memori | Batas modul harus dijaga lewat kode |
| AD-02 | **SCRFD-500M_KPS** (`det_500m.onnx`, 5 landmark) — menggantikan kandidat awal YOLOv8n-face per F0.4 | Ringan (~2,4 MiB), native ONNX + 5 landmark, menghindari copyleft GPL-3.0/AGPL-3.0 | Judul proyek menunggu keputusan resmi apakah disesuaikan |
| AD-03 | **MobileFaceNet@WebFace600K** (`w600k_mbf.onnx`, 512-d) — menggantikan default awal `w600k_r50` per F0.4 | Sangat ringan (~13 MiB), cepat di CPU, cocok untuk laptop RAM 8 GB | Akurasi pada kondisi sulit/demografi beragam perlu dievaluasi pada F8 |
| AD-04 | Inference dengan ONNX Runtime (`CPUExecutionProvider` sebagai baseline stabil); PyTorch tidak diperlukan di runtime | Satu runtime ringan saat aplikasi berjalan, hemat RAM | GPU CUDA opsional setelah konflik versi `onnxruntime` & CUDA diselesaikan |
| AD-05 | CPU fallback memakai **model yang sama** | Embedding dari model berbeda tidak dapat dibandingkan | Model diganti berarti registrasi ulang (`model_id` divalidasi di matcher) |
| AD-06 | Embedding dienkripsi AES-256-GCM, pencocokan di memori dengan NumPy | Skala satu kelas kecil; pgvector tidak diperlukan | Kunci dikelola di luar database |
| AD-07 | Browser mengirim frame JPEG lewat HTTP (1–2 fps) | Lebih mudah diuji daripada streaming video | Bukan video real-time penuh |
| AD-08 | Demo sebagai instance dan database terpisah | Isolasi data dan izin | Konfigurasi ganda |
| AD-09 | Native install untuk development; Docker untuk pilot | RAM 8 GB | Perlu panduan dua lingkungan |

"Real-time" pada proyek ini berarti respons per transaksi sesuai NFR-01/02.

## 2. Kompatibilitas Teknologi
Versi di bawah adalah **kandidat**. Versi final dikunci pada Fase 0 setelah smoke test di laptop target.

| Komponen | Kandidat | Catatan |
|---|---|---|
| Python | 3.13.0 (aktif di `backend/.venv`) | Seluruh paket inti F1 berjalan dan lulus uji; `DEVELOPMENT_GUIDE.md` awal menyebut 3.12 |
| PyTorch | Tidak diperlukan pada runtime aplikasi | Hanya relevan bila suatu saat dilakukan ekspor/training |
| onnxruntime | `1.32.0` CPU (baseline F1 stabil) | Jalur GPU membutuhkan `onnxruntime-gpu<1.27` (CUDA 12.x) atau toolkit CUDA 13.x + cuDNN 9.x; jangan pasang `onnxruntime` dan `onnxruntime-gpu` sekaligus |
| OpenCV | `opencv-python-headless` | Kamera ditangani browser; hindari memasang ganda dengan `opencv-python` |
| Node.js | LTS aktif (v22.20.0 terdeteksi) | Untuk React + Vite |
| PostgreSQL | 18.1 (native terdeteksi) | Belum diuji migrasi aplikasi (dijadwalkan F2) |
| Tailwind CSS | 4.x | Konfigurasinya berbeda dari 3.x; jangan dicampur |

**GPU:** RTX 2050 laptop memiliki VRAM 4 GB (driver `572.42`, CUDA driver `12.8`). Pada F1, `CPUExecutionProvider` menjadi baseline karena konflik pemasangan ganda `onnxruntime` + `onnxruntime-gpu` dan ketidaksesuaian kebutuhan CUDA 13.x pada ORT `1.32.0`.

**Anggaran sumber daya (laptop 8 GB):**
- Jalankan **satu** instance backend pada satu waktu (development *atau* demo), dengan satu worker Uvicorn. Dua instance berarti model dimuat dua kali.
- Model dimuat sekali saat start; inference diserialkan dengan satu antrean; batas memori GPU ONNX Runtime diatur bila CUDA diaktifkan.
- Training/ekspor memakai virtual environment terpisah dan tidak berjalan bersamaan dengan aplikasi.
- Runtime ONNX memakai decoding multi-stride SCRFD, NMS, dan alignment sendiri (`backend/app/cv/`) tanpa ketergantungan paket `insightface` atau `ultralytics` saat produksi.

**Dependency tambahan:** Alembic (migrasi), Argon2 (kata sandi), `cryptography`, pytest, openpyxl, dan satu library PDF.

## 3. Lisensi Model dan Dataset
| Aset | Ketentuan yang ditemukan | Dampak |
|---|---|---|
| Kode InsightFace | MIT | Aman dipakai sesuai ketentuan MIT |
| **Model pretrained InsightFace `buffalo_sc`** (`det_500m.onnx` & `w600k_mbf.onnx` — **aktif di F1**) | **Hanya riset non-komersial** | Sesuai untuk prototype akademik; pilot operasional/komersial wajib memperoleh lisensi (`recognition-oss-pack@insightface.ai`) atau mengganti model |
| Ultralytics YOLOv8 / YOLOv8-face (tidak dipakai di F1) | AGPL-3.0 / GPL-3.0 / lisensi bobot tidak jelas | Dihindari pada F1 untuk mengurangi risiko copyleft |
| WIDER FACE | Dilaporkan CC BY-NC-ND 4.0, riset non-komersial | Periksa ketentuan asli sebelum penggunaan riset |

Sumber:
- https://github.com/deepinsight/insightface (melalui halaman paket https://pypi.org/project/insightface/1.0/)
- https://www.insightface.ai/solutions/face-recognition-licensing
- https://huggingface.co/Ultralytics/YOLOv8
- https://pypi.org/project/uniface/3.5.0/

Lisensi repository FacePress sendiri belum ditetapkan dan harus kompatibel dengan weight detector yang dipilih. **Jangan mendistribusikan weight** bersama repository.

**Gerbang keputusan sebelum pilot:** (a) peroleh lisensi/izin tertulis, atau (b) ganti model dengan alternatif berlisensi permisif (misalnya pasangan YuNet dan SFace dari OpenCV Zoo, setelah lisensinya diverifikasi). Opsi (b) mengubah judul dan ruang penelitian, sehingga harus dibahas dengan pembimbing. Detector dan recognizer dibuat sebagai antarmuka agar dapat diganti.

## 4. Diagram Arsitektur
```mermaid
flowchart TB
  B[React SPA] -->|HTTPS REST| API[API Layer]
  subgraph BE[FastAPI Modular Monolith]
    API --> SVC[Service / Business Logic]
    SVC --> REPO[Repository]
    SVC --> CVI[CV Interface]
    CVI -.->|opsional| L
    CVI --> DET[SCRFD-500M_KPS]
    CVI --> Q[Quality]
    L[Liveness - Tambahan]
    CVI --> REC[MobileFaceNet@WebFace600K]
  end
  REPO --> DB[(PostgreSQL)]
```

Aturan dependensi:
- `api` hanya memvalidasi input dan memanggil service.
- `services` memuat aturan bisnis dan tidak mengimpor FastAPI.
- `repositories` adalah satu-satunya akses database.
- `cv` tidak mengetahui database, HTTP, atau mahasiswa; masukannya gambar, keluarannya deteksi dan embedding.

## 5. Struktur Folder Rencana
```text
facepress/
├── backend/app/{api,core,services,repositories,models,schemas,cv,demo}
├── backend/{tests,alembic}
├── frontend/src/{pages,components,api,routes,auth}
├── research/{datasets,experiments,reports}
├── backend/models/  # tidak di-commit (det_500m.onnx, w600k_mbf.onnx)
└── docs/
```

## 6. Data Flow Diagram
```mermaid
flowchart LR
  A[Admin] -->|identitas, sampel wajah| P1((1 Registrasi))
  P1 --> D1[(Embedding)]
  K[Kamera kiosk] -->|frame| P2((2 Pengenalan))
  D1 --> P2
  P2 -->|identitas| P3((3 Presensi))
  D2[(Jadwal dan sesi)] --> P3
  P3 --> D3[(Kehadiran)]
  D3 --> P4((4 Laporan))
  P4 --> A
  P1 & P3 --> D4[(Audit log)]
```

## 7. Activity Diagram Presensi
```mermaid
flowchart TD
  S([Mulai]) --> A{Sesi aktif?}
  A -- Tidak --> X([Tolak])
  A -- Ya --> C[Ambil frame]
  C --> F{Tepat satu wajah?}
  F -- Tidak --> C
  F -- Ya --> Q{Kualitas baik?}
  Q -- Tidak --> C
  Q -- Ya --> L{Liveness lolos atau nonaktif?}
  L -- Tidak --> M[Verifikasi manual dosen]
  L -- Ya --> R{Dikenali?}
  R -- Tidak --> M
  R -- Ya --> D{Sudah tercatat?}
  D -- Ya --> X
  D -- Tidak --> W[Tentukan status dan simpan] --> E([Selesai])
  M --> D
```
Pengambilan ulang frame dibatasi (misalnya 10 kali) sebelum diarahkan ke verifikasi manual.

Use Case Diagram dan Sequence Diagram tersedia di SRS.md.

## 8. Deployment Diagram
```mermaid
flowchart LR
  subgraph Dev[Laptop Developer]
    V[Vite] --> U[Uvicorn: prod-dev] --> P1[(facepress)]
    V --> U2[Uvicorn: demo] --> P2[(facepress_demo)]
  end
  subgraph Pilot[Server Kampus - rencana]
    N[Reverse proxy HTTPS] --> APP[Container FastAPI] --> PG[(PostgreSQL)]
    N --> FE[File statis React]
    PG --> BK[(Backup terenkripsi)]
  end
  CL[PC kelas + webcam] --> N
```
Dua proses backend pada diagram laptop dijalankan bergantian, bukan bersamaan (bagian 2). `APP_ENV=development` memakai rute yang sama dengan produksi.

Demo tidak di-deploy pada server pilot. Spesifikasi server ditentukan dari hasil benchmark dan beban puncak, bukan dari spesifikasi laptop developer.

## 9. Pemisahan Demo dan Produksi
| Lapisan | Produksi | Demo |
|---|---|---|
| Database dan user DB | `facepress` | `facepress_demo` |
| Environment | `APP_ENV=production` | `APP_ENV=demo` |
| Kunci JWT dan enkripsi | Terpisah | Terpisah |
| Endpoint unggah | Tidak didaftarkan | `/api/v1/demo/*` |
| Sumber presensi | `live_camera`, `manual`, `system` | `upload_simulation` |
| Build frontend | Tanpa halaman demo | Dengan halaman demo |
| Laporan | Resmi | Berlabel "SIMULASI – BUKAN DATA RESMI" |

## 10. Keamanan pada Tingkat Arsitektur
- Access token JWT berumur pendek; refresh token di cookie `HttpOnly` dengan proteksi CSRF.
- Rate limiting pada login dan endpoint CV.
- Ukuran dan tipe gambar divalidasi; gambar diproses di memori dan tidak dicatat di log.
- Kiosk memakai token terbatas yang hanya berlaku untuk satu sesi aktif.

Rincian lengkap akan dimuat di SECURITY_AND_PRIVACY.md.

## 11. Catatan Regulasi
Selain UU 27/2022, peraturan pelaksananya, **PP 33/2026**, ditetapkan 16 Juli 2026 dan dilaporkan mulai berlaku **16 Januari 2027**. Data biometrik termasuk data pribadi spesifik. Tanggal berlaku itu jatuh sekitar dua minggu setelah versi dokumen ini. Penilaian dampak pelindungan data untuk pemrosesan berisiko tinggi, termasuk data biometrik, perlu diselesaikan **sebelum** pemrosesan data relawan atau mahasiswa; kebutuhan petugas pelindungan data dikaji bersama institusi. Dokumen ini bukan nasihat hukum.

- https://legaltrans.id/downloads/pp-33-tahun-2026-pelindungan-data-pribadi.pdf
- https://www.kres.id/pp-33-2026-aturan-pelaksana-uu-pdp
- https://verihubs.com/blog/pp-33-tahun-2026
