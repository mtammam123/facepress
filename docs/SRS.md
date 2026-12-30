# FacePress — Software Requirements Specification

Versi 0.2 · Acuan: PROJECT_REQUIREMENTS.md (kode FR, NFR, AC tidak diulang di sini)

## 1. Pendahuluan
Dokumen ini menjelaskan perilaku perangkat lunak FacePress. Istilah:

- **Embedding:** vektor 512 dimensi yang mewakili ciri wajah.
- **Cosine similarity:** ukuran kemiripan dua embedding (−1 sampai 1). Nilai ini bukan persentase keyakinan.
- **Threshold:** batas minimum similarity agar identitas diterima.
- **Liveness:** pemeriksaan bahwa objek di depan kamera adalah orang hidup.
- **Mode kiosk:** kamera kelas yang dijalankan dari akun dosen.

## 2. Lingkungan Operasi
Aplikasi web pada browser modern. Akses kamera browser memerlukan HTTPS atau `localhost`. Development pada Windows 11.

## 3. Use Case
```mermaid
flowchart LR
  SA[Super Admin] --> U1[Kelola peran, konfigurasi, audit]
  AA[Admin Akademik] --> U2[Kelola data akademik]
  AA --> U3[Registrasi wajah]
  D[Dosen] --> U4[Buka sesi dan jalankan kiosk]
  D --> U5[Koreksi dan laporan]
  M[Mahasiswa] --> U6[Presensi di kiosk]
  M --> U7[Lihat riwayat]
  T[Penguji Demo] --> U8[Demo unggah foto]
```
Penguji Demo adalah akun khusus di environment demo, bukan peran produksi kelima.

## 4. Spesifikasi Alur Utama

### UC-01 Registrasi Wajah
**Prasyarat:** data mahasiswa tersedia dan persetujuan aktif (FR-08).

1. Admin memilih mahasiswa dan mengaktifkan kamera.
2. Sistem mendeteksi tepat satu wajah.
3. Sistem memeriksa ukuran, ketajaman, pencahayaan, dan pose.
4. Sistem mengambil 5 sampel: depan, kiri, kanan, atas, bawah.
5. Sistem membuat embedding tiap sampel dan memeriksa konsistensi antarsampel.
6. Sistem memeriksa kemiripan dengan mahasiswa lain untuk mencegah registrasi ganda.
7. Embedding disimpan terenkripsi beserta nama dan versi model. Foto mentah dibuang oleh aplikasi. Data gambar untuk penelitian dikumpulkan terpisah dengan persetujuan tersendiri (RESEARCH_METHODOLOGY.md).
8. Admin menerima konfirmasi.

Pembaruan mengaktifkan registrasi baru lalu **menghapus** embedding lama (minimisasi data). Penghapusan menghilangkan embedding secara permanen dan mencatat peristiwanya tanpa menyimpan data biometrik.

### UC-02 Presensi Kiosk
Urutan: (1) periksa sesi aktif, (2) aktifkan kamera, (3) deteksi tepat satu wajah, (4) periksa kualitas, (5) liveness bila diaktifkan, (6) alignment dan embedding, (7) cocokkan dengan peserta kelas, (8) periksa ulang sesi dan duplikasi, (9) tentukan status dan simpan. Frame diambil ulang paling banyak 10 kali sebelum diarahkan ke verifikasi manual. Kiosk memakai token terbatas untuk satu sesi, bukan token akun dosen.

```mermaid
sequenceDiagram
  participant D as Dosen
  participant B as Browser
  participant A as FastAPI
  participant V as CV Engine
  participant DB as PostgreSQL
  D->>B: Buka sesi
  B->>A: POST sesi
  A->>DB: Simpan sesi aktif
  B->>A: Kirim frame
  A->>V: Deteksi dan cek kualitas
  V-->>A: Satu wajah dan landmark
  opt LIVENESS_MODE bukan off
    A->>V: Liveness
  end
  A->>V: Embedding
  A->>DB: Ambil embedding peserta kelas
  A->>A: Cocokkan dan terapkan threshold
  A->>DB: Cek sesi dan duplikasi, simpan
  A-->>B: Nama, status, waktu
```

### Aturan Penentuan Status
- `waktu_server ≤ mulai_sesi + toleransi` → HADIR, selain itu TERLAMBAT. `mulai_sesi` adalah waktu mulai **terjadwal** pada sesi (untuk sesi tanpa jadwal: waktu dibuka).
- Waktu selalu berasal dari server. Penyimpanan memakai UTC, tampilan memakai zona waktu institusi (default Asia/Jakarta).
- Saat sesi ditutup, peserta tanpa record ditandai TIDAK_HADIR dengan sumber `system`. Sesi yang melewati waktu selesai ditutup otomatis.
- IZIN dan SAKIT diinput oleh dosen atau admin.

### UC-03 Demo Attendance
1. Penguji mendaftarkan foto sampel untuk DEMO-001.
2. Penguji mengunggah **foto lain** dan melihat preview.
3. Sistem mendeteksi wajah, membuat embedding, dan mencocokkan hanya dengan data demo.
4. Sistem menampilkan identitas, similarity, threshold, dan keputusan.
5. Jika cocok, sistem menyimpan presensi simulasi berlabel DEMO.

**Data demo:** Cristiano Ronaldo (DEMO), NIM DEMO-001, Informatika, Computer Vision.

**Waktu 08:00:15:** dihasilkan melalui jam simulasi yang dapat diatur di environment demo (sesi mulai 08:00:00). Status HADIR dan keterangan TEPAT WAKTU tetap dihitung oleh aturan status, bukan ditulis tetap di kode.

Liveness tidak diterapkan pada unggah foto, dan hal ini ditampilkan pada layar hasil. Halaman demo tidak disertakan dalam build frontend produksi.

| Uji negatif | Hasil |
|---|---|
| Wajah tidak terdaftar | UNKNOWN_FACE |
| Banyak wajah | MULTIPLE_FACES |
| Kualitas rendah | POOR_QUALITY |
| Tanpa wajah | NO_FACE |

## 5. Penanganan Kesalahan
| Kode | Kondisi | HTTP | Pesan kepada pengguna |
|---|---|:-:|---|
| NO_FACE | Wajah tidak ditemukan | 422 | Posisikan wajah di dalam bingkai |
| MULTIPLE_FACES | Lebih dari satu wajah | 422 | Pastikan hanya satu orang di depan kamera |
| POOR_QUALITY | Buram, gelap, terlalu kecil, pose ekstrem | 422 | Perbaiki posisi atau pencahayaan |
| UNKNOWN_FACE | Di bawah threshold atau ambigu | 200, `matched=false` | Wajah tidak dikenali |
| LIVENESS_FAILED | Liveness gagal | 422 | Ulangi atau hubungi dosen |
| DUPLICATE_ATTENDANCE | Sudah tercatat | 409 | Presensi sudah tercatat |
| SESSION_EXPIRED | Sesi tidak aktif | 409 | Sesi presensi tidak aktif |
| CAMERA_UNAVAILABLE | Izin ditolak/kamera sibuk | di browser | Periksa izin kamera |
| DB_ERROR | Database gagal | 503 | Presensi belum tersimpan |

Respons UNKNOWN_FACE tidak menampilkan nama kandidat terdekat. Daftar lengkap kode, termasuk kesalahan akses dan persetujuan, ada di API_SPECIFICATION.md.

## 6. State Sesi Presensi
```mermaid
stateDiagram-v2
  [*] --> TERJADWAL
  TERJADWAL --> AKTIF: dibuka dosen
  AKTIF --> DITUTUP: ditutup atau waktu habis
  TERJADWAL --> DIBATALKAN
  DITUTUP --> [*]
```

## 7. Antarmuka
- **Halaman:** Login, Dashboard, Mahasiswa, Dosen, Mata Kuliah, Jadwal, Registrasi Wajah, Live Attendance, Demo Attendance (build demo saja), Riwayat, Laporan, Pengaturan.
- **Tema:** dark navy, slate, putih, aksen biru; responsif.
- **API:** REST JSON di bawah `/api/v1`; gambar dikirim sebagai multipart, maksimum 5 MB, format JPEG/PNG.
- **Perangkat:** webcam minimal 720p disarankan.

## 8. Keterlacakan
| Alur | FR | AC |
|---|---|---|
| UC-01 | FR-08 s.d. FR-10, FR-26 | AC-08, AC-09, AC-16 |
| UC-02 | FR-11 s.d. FR-16, FR-22 | AC-01 s.d. AC-07, AC-15, AC-18 |
| UC-03 | FR-21 | AC-12 s.d. AC-14, AC-17 |
| Pengelolaan | FR-01 s.d. FR-07, FR-17 s.d. FR-20, FR-23, FR-24 | AC-10, AC-11 |
