# FacePress — User Manual

Versi 0.1 · **Rancangan:** aplikasi belum dibuat. Manual ini menjelaskan perilaku yang direncanakan; tangkapan layar ditambahkan setelah implementasi.

## 1. Masuk
Masukkan nama pengguna dan kata sandi. Pada login pertama, ganti kata sandi. Lupa kata sandi: minta admin akademik meresetnya.

## 2. Admin Akademik
**Data akademik:** isi berurutan: fakultas → program studi → tahun akademik/semester → mata kuliah → dosen → kelas → mahasiswa → peserta kelas → jadwal.

**Registrasi wajah:**
1. Pastikan mahasiswa membaca pemberitahuan dan menyetujui. Tanpa persetujuan, registrasi ditolak.
2. Buka **Registrasi Wajah**, pilih mahasiswa, izinkan kamera.
3. Ambil lima pose: depan, kiri, kanan, atas, bawah. Satu orang, cahaya cukup, tanpa masker.
4. Tekan **Selesai**.

**Pencabutan atau penghapusan:** buka profil mahasiswa, pilih cabut persetujuan atau hapus data wajah. Tindakan ini permanen.

## 3. Dosen
1. Buka **Live Attendance**, pilih kelas, lalu **Buka Sesi**.
2. Jalankan kiosk. Kiosk hanya berfungsi untuk sesi itu; awasi selama presensi.
3. Mahasiswa yang gagal dikenali dicatat manual setelah identitasnya Anda periksa.
4. Isi IZIN atau SAKIT bila perlu, lalu **Tutup Sesi**. Peserta tanpa catatan menjadi TIDAK HADIR.
5. Koreksi lewat **Riwayat**; alasan wajib diisi.

## 4. Mahasiswa
Berdiri sendirian di depan kamera, sekitar 0,4–1,5 m, menghadap lurus. Tunggu nama dan status muncul. Riwayat kehadiran dilihat di akun sendiri. Anda boleh memilih presensi manual dan dapat mengajukan penghapusan data wajah.

## 5. Super Admin
Mengelola akun dan peran, pengaturan (toleransi, threshold, retensi), serta audit log. Ubah threshold hanya berdasarkan hasil kalibrasi.

## 6. Penguji Demo
Hanya di instance demo. Daftarkan foto referensi DEMO-001, unggah **foto lain**, lalu baca identitas, similarity, threshold, dan keputusan. Similarity bukan persentase keyakinan. Semua hasil berlabel **SIMULASI – BUKAN DATA RESMI**, dan liveness tidak diterapkan.

## 7. Masalah Umum
| Pesan | Tindakan |
|---|---|
| Posisikan wajah di dalam bingkai | Hadap kamera, dekatkan wajah |
| Pastikan hanya satu orang | Minta orang lain menjauh |
| Perbaiki posisi atau pencahayaan | Hindari cahaya dari belakang, diam sejenak |
| Wajah tidak dikenali | Coba lagi; lalu lapor ke dosen |
| Presensi sudah tercatat | Tidak perlu mengulang |
| Sesi presensi tidak aktif | Minta dosen membuka sesi |
| Periksa izin kamera | Izinkan kamera di browser; tutup aplikasi lain yang memakainya |
| Presensi belum tersimpan | Gangguan sistem; dosen mencatat dan memasukkan nanti |
