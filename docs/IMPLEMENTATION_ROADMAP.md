# FacePress — Implementation Roadmap

Versi 0.1 · Acuan: PROJECT_REQUIREMENTS.md

Tujuan: urutan fase, milestone, dan syarat keluar. Rincian tugas ada di IMPLEMENTATION_PLAN.md. Jadwal kalender belum ditetapkan karena bergantung pada tenggat dan waktu yang tersedia. Ukuran: K kecil, S sedang, B besar (relatif).

```mermaid
flowchart LR
  F0[F0 Fondasi] --> F1[F1 Inti CV] --> F2[F2 Backend inti] --> F3[F3 Akademik] --> F4[F4 Registrasi] --> F5[F5 Presensi] --> F6[F6 Demo] --> G{MVP lulus uji?}
  G -->|ya| F7[F7 Tambahan] --> F8[F8 Evaluasi dan laporan]
  G -->|waktu tidak cukup| F8
  F0 -.->|persetujuan etik| F8
```

| Fase | Isi | Ukuran | Syarat keluar |
|---|---|:-:|---|
| F0 | Smoke test GPU/CPU, kunci versi, pilih weight (lisensi + SHA-256), ajukan persetujuan | K | Versi terkunci; keputusan bagian "terbuka" dijawab |
| F1 | Deteksi, alignment, kualitas, embedding, matcher; tanpa API | S | Tes CV lulus; latensi awal dan memori terukur |
| F2 | Skema, auth, RBAC, audit, kerangka frontend | S | Matriks akses dasar lulus |
| F3 | Data akademik dan enrollment | S | CRUD dan kepemilikan kelas teruji |
| F4 | Consent, registrasi 5 pose, enkripsi, penghapusan | S | AC-08, 09, 16 lulus |
| F5 | Sesi, kiosk, manual, koreksi, rekap | B | AC-01–07, 10, 11, 15 lulus |
| F6 | Instance demo | K | AC-12–14, 17 lulus |
| F7 | Liveness, ekspor, dashboard | S | AC-18 (bila liveness); ekspor teruji |
| F8 | Kalibrasi, evaluasi, UAT, penulisan hasil | B | Laporan lengkap dari data nyata |

**Milestone:** M1 pipeline CV berjalan (F1) · M2 presensi ujung ke ujung (F5) · M3 MVP (F6) · M4 laporan evaluasi (F8).

**Jika waktu menipis,** pangkas berurutan: dashboard → ekspor → liveness. Jangan memangkas keamanan, consent, atau evaluasi.

**Di luar roadmap:** pilot kampus (lihat DEPLOYMENT_GUIDE.md dan gerbang di SECURITY_AND_PRIVACY.md).
