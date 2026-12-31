# FacePress — Project Overview

Versi 0.3 (sinkronisasi pasca-F1) · 1 Januari 2027

## 1. Identitas
**Judul:** Sistem Presensi Mahasiswa Berbasis Pengenalan Wajah Menggunakan YOLOv8 dan ArcFace.

> **Catatan sinkronisasi model (F0.4 / F1):** Judul penelitian di atas **belum diubah** dan menunggu persetujuan pemilik proyek/pembimbing apabila perlu disesuaikan. Pada implementasi aktual F1, FacePress menggunakan **SCRFD-500M_KPS** (deteksi wajah + 5 landmark) dan **MobileFaceNet@WebFace600K** (ekstraksi embedding 512-d) via ONNX Runtime CPU sesuai rekomendasi [f04-model-selection.md](../research/reports/f04-model-selection.md) untuk menghindari risiko copyleft GPL-3.0/AGPL-3.0 dan menyesuaikan batas RAM 8 GB.

FacePress adalah prototype presensi mahasiswa. Detector wajah (implementasi aktual: SCRFD-500M_KPS) mendeteksi wajah beserta 5 landmark, model pengenalan wajah (implementasi aktual: MobileFaceNet@WebFace600K) menghasilkan representasi (embedding) 512-d, lalu sistem mencatat kehadiran pada sesi perkuliahan yang aktif.

## 2. Tujuan dan Ukuran Keberhasilan
| Kode | Tujuan | Bukti keberhasilan |
|---|---|---|
| G1 | Presensi otomatis berbasis wajah | Alur presensi webcam lulus uji fungsional |
| G2 | Integrasi pipeline deteksi dan pengenalan wajah (F1 aktual: SCRFD-500M_KPS + MobileFaceNet@WebFace600K) | Pipeline deteksi, cek kualitas, alignment, embedding, dan pencocokan lulus uji |
| G3 | Mengurangi kecurangan | Duplikasi ditolak (MVP); percobaan spoofing diukur dan dilaporkan, dengan atau tanpa liveness |
| G4 | Mempermudah pengelolaan data | Rekap dan koreksi beraudit berjalan (MVP); ekspor PDF/Excel (Tambahan) |
| G5 | Menguji akurasi dan performa | Laporan FAR, FRR, TAR, ROC, mAP, dan latensi dari pengujian nyata |
| G6 | Menyiapkan jalan menuju pilot | Prasyarat pilot (bagian 7) terdokumentasi beserta statusnya; pemenuhannya di luar lingkup prototype |

G3 bersifat terbatas: sistem **mengurangi**, bukan menghilangkan, peluang titip presensi.

## 3. Analisis Kelayakan
| Aspek | Penilaian | Catatan |
|---|---|---|
| Teknis | Layak | Memakai model pretrained (`buffalo_sc`); tidak perlu melatih model dari nol |
| Perangkat | Layak dengan batasan | CPU baseline berjalan lancar (p95 end-to-end 223,5 ms, peak RAM 192 MiB); GPU RTX 2050 4 GB belum diaktifkan pada ORT 1.32.0 |
| Data | Bersyarat | Data wajah memerlukan persetujuan tertulis partisipan |
| Lisensi | Layak untuk riset; **belum jelas untuk pilot** | Lihat SYSTEM_ARCHITECTURE.md bagian 3 |
| Hukum | Bersyarat | Data biometrik tergolong data pribadi spesifik |
| Operasional | Layak | Dosen mengawasi mode kiosk di kelas |
| Biaya | Rendah untuk prototype | Lisensi komersial dan server kampus belum dihitung |

**Kesimpulan:** prototype akademik layak dikerjakan. Penggunaan resmi di kampus belum dapat diputuskan sebelum lisensi, persetujuan institusi, dan evaluasi hukum selesai.

## 4. Analisis Risiko
Skala: T = tinggi, S = sedang, R = rendah.

| ID | Risiko | Peluang | Dampak | Mitigasi |
|---|---|---|---|---|
| R1 | Spoofing dengan foto atau video | T | T | MVP: pengawasan dosen dan pengujian serangan. Tambahan: liveness dasar. Risiko sisa tetap ada |
| R2 | Salah mengenali orang (false accept) | S | T | Threshold dikalibrasi, margin kandidat kedua, koreksi beraudit |
| R3 | Mahasiswa sah ditolak (false reject) | S | S | Beberapa sampel registrasi, alternatif non-biometrik |
| R4 | Kebocoran embedding | R | T | Enkripsi, RBAC, audit, retensi terbatas |
| R5 | Lisensi model atau dataset tidak sesuai penggunaan | T | T | Catat lisensi; minta izin/lisensi sebelum pilot |
| R6 | Persetujuan institusi tidak diperoleh | S | T | Ajukan sejak Fase 0; riset memakai relawan |
| R7 | Kinerja berbeda antarkelompok atau kondisi | S | T | Uji per kondisi dan laporkan apa adanya |
| R8 | Konflik versi CUDA/dependency di Windows | T | S | Kunci versi setelah smoke test; sediakan jalur CPU |
| R9 | RAM 8 GB tidak mencukupi | S | S | Tanpa Docker saat development; model dimuat sekali |
| R10 | Data demo tercampur data produksi | R | T | Database, proses, dan kunci rahasia terpisah |
| R11 | Cakupan terlalu besar | T | S | Kerjakan per fase; MVP didahulukan |

## 5. Ruang Lingkup
Dikerjakan oleh **satu orang**, sehingga lingkup dibagi bertingkat. Prioritas rinci ada di PROJECT_REQUIREMENTS.md.

| Tingkat | Isi | Aturan |
|---|---|---|
| **Wajib (MVP)** | Autentikasi, mahasiswa, dosen, akademik, persetujuan dan registrasi wajah, pengenalan wajah, presensi kiosk dan manual, demo unggah foto, pengelolaan presensi, keamanan dan audit, konfigurasi, evaluasi akurasi dan performa | Harus selesai dan teruji |
| **Tambahan** | Liveness dasar, dashboard, ekspor PDF/Excel | Dikerjakan setelah MVP lulus uji |
| **Ditunda** | Presensi mandiri 1:1, fine-tuning detector, deployment pilot | Tidak dikerjakan tanpa keputusan baru |

**Tidak termasuk:** aplikasi mobile native, integrasi SIAKAD, presensi mandiri dari luar kelas, pengenalan banyak wajah sekaligus, pengawasan CCTV, penentuan emosi/usia/jenis kelamin, dan deployment multi-kampus.

## 6. Batasan Penelitian
1. Satu wajah per transaksi presensi.
2. Pencocokan 1:N hanya terhadap mahasiswa terdaftar pada kelas sesi aktif.
3. Kamera webcam dalam ruangan; jarak awal yang diuji 0,4–1,5 m.
4. Hasil berlaku untuk perangkat, data, dan kondisi yang diuji saja.
5. Liveness **bukan bagian MVP**. Jika dikerjakan, sifatnya dasar dan tidak diklaim setara produk bersertifikasi.
6. MVP memakai model pretrained tanpa fine-tuning.

## 7. Prasyarat Pilot Kampus
- Persetujuan tertulis institusi dan, bila berlaku, komite etik.
- Lisensi model dan dataset yang sesuai dengan penggunaan pilot.
- Penilaian dampak pelindungan data dan peninjauan ahli hukum.
- Alternatif presensi non-biometrik tanpa merugikan mahasiswa.
- Pengujian teknis dan UAT selesai, dengan threshold terkalibrasi.
- Server terpisah dari laptop developer, HTTPS, serta backup teruji.

## 8. Catatan tentang Identitas Demo
"Cristiano Ronaldo (DEMO)" adalah identitas simulasi, bukan mahasiswa dan bukan bentuk dukungan dari yang bersangkutan.

- Foto tidak disertakan dalam repository. Penguji menambahkannya secara lokal.
- Gunakan foto yang lisensinya mengizinkan pemakaian tersebut dan catat sumbernya. Lisensi hak cipta tidak otomatis mencakup persetujuan pemrosesan biometrik.
- Untuk publikasi atau presentasi di luar pengujian internal, disarankan memakai foto anggota tim yang memberikan persetujuan, dengan alur yang sama.

## 9. Status Dokumentasi
Status per 1 Januari 2027. Inti Computer Vision (`backend/app/cv/`) telah selesai diimplementasikan dan diuji pada jalur CPU (F1). Backend API, database aplikasi, dan frontend belum dimulai (menunggu persetujuan F2).

| No | Dokumen | Lokasi | Status |
|---|---|---|---|
| 1–4 | PROJECT_OVERVIEW, PROJECT_REQUIREMENTS, SRS, SYSTEM_ARCHITECTURE | `docs/` | Disinkronkan ke implementasi F1 (versi 0.3) |
| 5–6 | DATABASE_DESIGN, API_SPECIFICATION | `docs/` | Draf 0.1 |
| 7 | COMPUTER_VISION_DESIGN | `docs/` | Disinkronkan ke implementasi F1 (versi 0.2) |
| 8–13 | RESEARCH_METHODOLOGY, TESTING_PLAN, SECURITY_AND_PRIVACY, IMPLEMENTATION_ROADMAP, DEPLOYMENT_GUIDE, USER_MANUAL | `docs/` | Draf 0.1 (RESEARCH_METHODOLOGY diselaraskan catatan model) |
| 14 | CLAUDE.md | akar repository | Disinkronkan pasca-F1 |
| 15 | .clinerules/01-facepress.md | akar repository | Draf 0.1 |
| 16–18 | IMPLEMENTATION_PLAN, TASK_CHECKLIST, DEVELOPMENT_GUIDE | `docs/` | Diperbarui status F1 |
| 19 | README.md | akar repository | Disinkronkan pasca-F1 |
