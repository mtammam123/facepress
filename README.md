# FacePress

Sistem Presensi Mahasiswa Berbasis Pengenalan Wajah Menggunakan YOLOv8 dan ArcFace — prototype akademik.

> **Status (1 Januari 2027):** Fase **F1 (Inti CV `backend/app/cv/`)** selesai dan difinalisasi pada baseline CPU menggunakan **SCRFD-500M_KPS + MobileFaceNet@WebFace600K** (58 passed; judul penelitian di atas belum diubah dan menunggu persetujuan penyesuaian). Backend API, database aplikasi, dan frontend belum dimulai. Sistem **belum boleh** dipakai untuk presensi resmi.

## Ringkasan
- Presensi kiosk kelas yang diawasi dosen, satu wajah per transaksi.
- Pipeline (implementasi aktual F1): SCRFD-500M_KPS → cek kualitas → alignment 5-titik → MobileFaceNet@WebFace600K → cosine similarity + margin → keputusan.
- Demo unggah foto pada instance dan database terpisah.
- Liveness adalah fitur tambahan, bukan bagian MVP.

## Dokumentasi
| Topik | Berkas |
|---|---|
| Gambaran, lingkup, risiko | [PROJECT_OVERVIEW](docs/PROJECT_OVERVIEW.md) |
| Kebutuhan dan kriteria terima | [PROJECT_REQUIREMENTS](docs/PROJECT_REQUIREMENTS.md), [SRS](docs/SRS.md) |
| Desain | [ARCHITECTURE](docs/SYSTEM_ARCHITECTURE.md), [DATABASE](docs/DATABASE_DESIGN.md), [API](docs/API_SPECIFICATION.md), [COMPUTER VISION](docs/COMPUTER_VISION_DESIGN.md) |
| Penelitian dan uji | [METHODOLOGY](docs/RESEARCH_METHODOLOGY.md), [TESTING](docs/TESTING_PLAN.md) |
| Keamanan | [SECURITY_AND_PRIVACY](docs/SECURITY_AND_PRIVACY.md) |
| Pelaksanaan | [ROADMAP](docs/IMPLEMENTATION_ROADMAP.md), [PLAN](docs/IMPLEMENTATION_PLAN.md), [CHECKLIST](docs/TASK_CHECKLIST.md), [DEVELOPMENT](docs/DEVELOPMENT_GUIDE.md), [DEPLOYMENT](docs/DEPLOYMENT_GUIDE.md) |
| Pengguna | [USER_MANUAL](docs/USER_MANUAL.md) |
| Agen AI | [CLAUDE.md](CLAUDE.md), `.clinerules/` |

## Keputusan yang Masih Terbuka
| No | Keputusan | Usulan saat ini |
|---|---|---|
| K1 | Liveness di luar MVP | Ya |
| K2 | Target FPIR ≤ 1% pada galeri 50 (NFR-12) | Disetujui bersama pembimbing |
| K3 | Sumber weight detector dan lisensi repository | F1 memakai SCRFD-500M_KPS (`buffalo_sc`, lisensi riset non-komersial); lisensi repo belum ditetapkan |
| K4 | Model InsightFace untuk riset non-komersial | Dipakai di F1 untuk prototype akademik; perlu lisensi/penggantian sebelum pilot |
| K5 | Foto identitas demo | Anggota tim/relawan yang menyetujui, bukan tokoh publik |
| K6 | Tenggat, waktu per minggu, pembimbing, komite etik | Perlu diisi |
| K7 | Jumlah relawan | 30–50 |
| K8 | Retensi presensi, audit, backup | Mengikuti institusi; backup 30 hari |
| K9 | Embedding lama dihapus saat registrasi ulang | Ya |

## Lisensi
Belum ditetapkan (lihat K3). Model dan dataset pihak ketiga memiliki ketentuan sendiri dan tidak disertakan.
