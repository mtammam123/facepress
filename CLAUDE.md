# FacePress — Panduan untuk Claude dan Cline

Prototype akademik presensi wajah (implementasi aktual F1: **SCRFD-500M_KPS + MobileFaceNet@WebFace600K** via ONNX Runtime CPU; judul penelitian awal masih menyebut YOLOv8 dan ArcFace menunggu persetujuan penyesuaian), dikerjakan satu orang. Stack: FastAPI, React + Vite + Tailwind 4, PostgreSQL, ONNX Runtime. Laptop target: Windows 11, RAM 8 GB, RTX 2050.

## Status
Fase **F1 (Inti CV `backend/app/cv/`) selesai dan difinalisasi** pada baseline CPU (58 passed). **Jangan memulai F2 (Backend Inti FastAPI) sebelum pemilik proyek menyetujui hasil finalisasi F1.** Perbarui bagian ini setelahnya.

## Baca sesuai tugas
| Tugas | Dokumen |
|---|---|
| Selalu | `docs/TASK_CHECKLIST.md`, fase terkait di `docs/IMPLEMENTATION_PLAN.md` |
| Lingkup, AC | `docs/PROJECT_REQUIREMENTS.md`, `docs/SRS.md` |
| Struktur | `docs/SYSTEM_ARCHITECTURE.md` |
| Database / API | `docs/DATABASE_DESIGN.md`, `docs/API_SPECIFICATION.md` |
| CV | `docs/COMPUTER_VISION_DESIGN.md` |
| Uji / evaluasi | `docs/TESTING_PLAN.md`, `docs/RESEARCH_METHODOLOGY.md` |
| Keamanan | `docs/SECURITY_AND_PRIVACY.md` |
| Setup, gaya kode | `docs/DEVELOPMENT_GUIDE.md` |

## Cara kerja
1. Kerjakan satu task ID pada satu waktu, sesuai urutan fase.
2. Sebelum mengubah, jelaskan rencana singkat dan berkas yang disentuh.
3. Tulis tes bersama fitur. Jalankan, lalu laporkan perintah dan hasil sebenarnya.
4. Centang checklist hanya bila kriteria selesai terpenuhi dan tes sudah dijalankan.
5. Bila dokumen bertentangan atau kurang jelas, berhenti dan tanya. Jangan memilih diam-diam.
6. Perubahan keputusan: usulkan, tunggu persetujuan, lalu perbarui dokumen terkait dalam perubahan yang sama.

Urutan acuan bila berbeda: REQUIREMENTS → SRS → ARCHITECTURE → dokumen desain → plan.

## Aturan arsitektur
- `api` → `services` → `repositories`. `services` tidak mengimpor FastAPI. Hanya `repositories` mengakses database.
- `cv` tidak mengenal database, HTTP, atau mahasiswa. Detector dan recognizer di balik antarmuka.
- Runtime memakai ONNX Runtime; jangan mengimpor `torch`, `ultralytics`, atau `insightface` di kode runtime `backend/app/`. (`insightface` hanya dipakai untuk verifikasi referensi di test suite.)
- Waktu dari server, disimpan UTC.
- Kode `app/demo` hanya dimuat saat `APP_ENV=demo`.

## Larangan
- Jangan commit model, dataset, foto wajah, embedding, `.env`, atau kunci.
- Jangan membuat model, dataset, atau embedding palsu untuk ditampilkan sebagai asli. Recognizer palsu hanya di folder tes.
- Jangan menulis tetap (hardcode) hasil pengenalan, status, atau waktu demo; jangan bergantung pada nama file.
- Jangan mencatat gambar, embedding, kata sandi, atau token di log.
- Jangan mengklaim lulus uji, angka akurasi, atau kesiapan pakai kampus tanpa bukti.
- Jangan mengunduh model atau dataset sebelum lisensinya dicatat dan disetujui.
- Jangan mengganti keputusan AD-01 s.d. AD-09 tanpa persetujuan.
- Jangan mengerjakan fitur Tambahan atau Ditunda sebelum MVP lulus uji.

## Hemat memori
Satu instance backend, satu worker. Jangan menjalankan training bersamaan dengan aplikasi. Model dimuat sekali.
