# FacePress — Project Requirements

Versi 0.2 · Acuan: PROJECT_OVERVIEW.md

Prioritas: **M** = wajib (MVP), **S** = tambahan (setelah MVP lulus uji), **C** = ditunda.

## 1. Peran dan Hak Akses
| Kemampuan | Super Admin | Admin Akademik | Dosen | Mahasiswa |
|---|:-:|:-:|:-:|:-:|
| Kelola akun dan peran | Ya | Akun dosen/mahasiswa | – | – |
| Kelola data akademik | Ya | Ya | Lihat kelas sendiri | Lihat jadwal sendiri |
| Registrasi/hapus data wajah | Hapus | Ya | – | Ajukan penghapusan |
| Buka/tutup sesi presensi | – | Ya | Kelas sendiri | – |
| Menjalankan kamera kiosk | – | Ya | Kelas sendiri | – |
| Lihat kehadiran | Semua | Semua | Kelas sendiri | Milik sendiri |
| Koreksi presensi | – | Ya | Kelas sendiri | – |
| Laporan dan ekspor | Ya | Ya | Kelas sendiri | Milik sendiri |
| Konfigurasi sistem | Ya | – | – | – |
| Audit log | Ya | – | – | – |

Tidak ada peran yang dapat melihat atau mengunduh nilai embedding. Akun Penguji Demo hanya ada di environment demo dan bukan peran produksi.

## 2. Kebutuhan Fungsional
| ID | Kebutuhan | Prioritas |
|---|---|:-:|
| FR-01 | Login, logout, refresh token, ganti kata sandi | M |
| FR-02 | Pembatasan akses berdasarkan peran dan kepemilikan kelas | M |
| FR-03 | Kelola data mahasiswa | M |
| FR-04 | Kelola data dosen | M |
| FR-05 | Kelola fakultas, program studi, mata kuliah, kelas, semester, tahun akademik (antarmuka CRUD sederhana) | M |
| FR-06 | Kelola peserta kelas (enrollment) | M |
| FR-07 | Kelola jadwal dan sesi presensi | M |
| FR-08 | Catat persetujuan biometrik sebelum registrasi wajah; pencabutan langsung menghapus embedding | M |
| FR-09 | Registrasi wajah multi-sampel dengan validasi kualitas | M |
| FR-10 | Perbarui dan hapus data wajah | M |
| FR-11 | Presensi webcam mode kiosk kelas | M |
| FR-12 | Tolak wajah tak dikenal, tanpa wajah, banyak wajah, dan kualitas buruk | M |
| FR-13 | Cegah presensi ganda dan presensi di luar sesi aktif | M |
| FR-14 | Tentukan status Hadir atau Terlambat | M |
| FR-15 | Input status Izin, Sakit, Tidak hadir | M |
| FR-16 | Presensi manual (alternatif non-biometrik) | M |
| FR-17 | Riwayat, filter, rekapitulasi | M |
| FR-18 | Koreksi presensi dengan alasan dan jejak audit | M |
| FR-19 | Ekspor PDF dan Excel | S |
| FR-20 | Dashboard ringkasan | S |
| FR-21 | Demo Attendance melalui unggah foto | M |
| FR-22 | Pemeriksaan liveness dasar sebagai modul terpisah | S |
| FR-23 | Audit log aktivitas penting | M |
| FR-24 | Konfigurasi threshold, toleransi keterlambatan, dan retensi | M |
| FR-25 | Presensi mandiri mahasiswa dengan verifikasi 1:1 | C |
| FR-26 | Mahasiswa mengajukan penghapusan data wajah; admin memproses | M |

FR-25 ditunda karena presensi tanpa pengawasan lebih rentan terhadap spoofing.

**Liveness (FR-22) bukan bagian MVP.** MVP mengandalkan pengawasan dosen. Konfigurasi `LIVENESS_MODE` bernilai `off` (default), `observe` (hasil dicatat, tidak memblokir), atau `enforce`.

## 3. Kebutuhan Non-Fungsional
Angka di bawah adalah **target desain, bukan hasil pengujian**.

| ID | Aspek | Target | Cara verifikasi |
|---|---|---|---|
| NFR-01 | Latensi pengenalan (GPU) | p95 ≤ 1 detik per permintaan, diukur di server | Benchmark ≥ 200 permintaan |
| NFR-02 | Latensi pengenalan (CPU) | p95 ≤ 3 detik | Benchmark yang sama |
| NFR-03 | API non-CV | p95 ≤ 500 ms pada 10 pengguna | Uji beban lokal |
| NFR-04 | False accept | FAR ≤ 0,1% pada data evaluasi | Kurva ROC; laporkan jumlah pasangan uji |
| NFR-05 | False reject | FRR ≤ 5% pada threshold terpilih | Sama |
| NFR-06 | Memori backend | ≤ 3 GB RSS saat inference | Pemantauan proses |
| NFR-07 | Keamanan | Kata sandi Argon2id, HTTPS pada pilot, embedding terenkripsi | Uji keamanan |
| NFR-08 | Reproduksibilitas | Versi dependency, hash model, dan konfigurasi eksperimen tercatat | Pengulangan eksperimen |
| NFR-09 | Maintainability | Modul CV dapat diuji tanpa API; cakupan tes logika presensi ≥ 80% | pytest-cov |
| NFR-10 | Usability | Presensi selesai ≤ 5 detik pada kondisi normal | UAT |
| NFR-11 | Responsif | Layar 360 px hingga desktop | Uji tampilan |
| NFR-12 | Salah terima pada identifikasi 1:N | FPIR ≤ 1% untuk galeri 50 orang (**usulan, perlu persetujuan**) | Uji open-set; laporkan ukuran galeri |

NFR-04 dan NFR-05 berlaku per pasangan (1:1). Presensi kiosk bersifat 1:N, sehingga peluang salah terima naik seiring ukuran galeri. Karena itu NFR-12 diukur terpisah (RESEARCH_METHODOLOGY.md).

Jika target NFR tidak tercapai, hasil sebenarnya dilaporkan beserta analisisnya.

## 4. Kriteria Penerimaan
| ID | Skenario | Hasil yang diharapkan | Acuan |
|---|---|---|---|
| AC-01 | Mahasiswa terdaftar hadir sebelum batas toleransi | Satu record berstatus HADIR | FR-11, FR-14 |
| AC-02 | Hadir setelah batas toleransi | Status TERLAMBAT | FR-14 |
| AC-03 | Presensi kedua pada sesi sama | Ditolak, tidak ada record baru | FR-13 |
| AC-04 | Wajah tak terdaftar | "Tidak dikenali", tidak ada record | FR-12 |
| AC-05 | Lebih dari satu wajah | Ditolak | FR-12 |
| AC-06 | Tidak ada wajah / gambar buram | Pesan yang sesuai, tidak ada record | FR-12 |
| AC-07 | Sesi sudah ditutup | Ditolak | FR-13 |
| AC-08 | Tanpa persetujuan aktif | Registrasi wajah ditolak | FR-08 |
| AC-09 | Data wajah dihapus | Mahasiswa tidak lagi dapat dikenali | FR-10 |
| AC-10 | Dosen mengakses kelas dosen lain | HTTP 403 | FR-02 |
| AC-11 | Koreksi status | Nilai lama, baru, pelaku, waktu, dan alasan tersimpan | FR-18 |
| AC-12 | Unggah foto demo yang cocok | Identitas DEMO-001 dan similarity tampil; tersimpan di database demo saja | FR-21 |
| AC-13 | Endpoint unggah dipanggil pada environment produksi | HTTP 404 | FR-21 |
| AC-14 | Nama file foto diubah | Hasil pengenalan tidak berubah | FR-21 |
| AC-15 | Database tidak tersedia | Pesan gagal; sistem tidak menyatakan presensi berhasil | FR-11 |
| AC-16 | Persetujuan dicabut | Embedding terhapus; wajah tidak lagi dikenali | FR-08 |
| AC-17 | Record bersumber `upload_simulation` dimasukkan ke database produksi | Ditolak oleh database | FR-21 |
| AC-18 | `LIVENESS_MODE=enforce` dan liveness gagal (hanya jika FR-22 dikerjakan) | `LIVENESS_FAILED`, tidak ada record | FR-22 |

## 5. Asumsi (mohon dikonfirmasi)
1. Toleransi keterlambatan default 15 menit, dapat diubah.
2. Presensi utama dilakukan di kelas dengan satu kamera yang diawasi dosen.
3. Ukuran kelas maksimum pada pilot sekitar 50 mahasiswa.
4. Retensi data wajah: sampai mahasiswa lulus, keluar, atau mencabut persetujuan.
5. Relawan penelitian berusia 18 tahun ke atas. Data anak memerlukan ketentuan tambahan.
