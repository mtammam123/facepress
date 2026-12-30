# FacePress

Sistem Presensi Mahasiswa Berbasis Pengenalan Wajah Menggunakan YOLOv8 dan ArcFace — prototype akademik.

> **Status (30 Desember 2026):** tahap dokumentasi. Belum ada kode, model, data, atau hasil pengujian. Sistem **belum boleh** dipakai untuk presensi resmi.

## Ringkasan
- Presensi kiosk kelas yang diawasi dosen, satu wajah per transaksi.
- Pipeline: YOLOv8n-face → alignment → ArcFace → cosine similarity → keputusan.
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
| K3 | Sumber weight detector dan lisensi repository | Ditentukan pada F0 |
| K4 | Model InsightFace untuk riset non-komersial | Diterima untuk prototype |
| K5 | Foto identitas demo | Anggota tim/relawan yang menyetujui, bukan tokoh publik |
| K6 | Tenggat, waktu per minggu, pembimbing, komite etik | Perlu diisi |
| K7 | Jumlah relawan | 30–50 |
| K8 | Retensi presensi, audit, backup | Mengikuti institusi; backup 30 hari |
| K9 | Embedding lama dihapus saat registrasi ulang | Ya |

## Lisensi
Belum ditetapkan (lihat K3). Model dan dataset pihak ketiga memiliki ketentuan sendiri dan tidak disertakan.
