# FacePress — Security and Privacy

Versi 0.1 · Acuan: SYSTEM_ARCHITECTURE.md bagian 9–11

Tujuan: menetapkan kontrol keamanan dan kewajiban data pribadi. Dokumen ini bukan nasihat hukum dan bukan pernyataan kepatuhan.

## 1. Aset dan Ancaman
| Aset / ancaman | Kontrol | Risiko sisa |
|---|---|---|
| Kebocoran embedding | AES-256-GCM, kunci di luar DB, tidak ada endpoint ekspor | Penyerang yang menguasai server memperoleh kunci |
| Spoofing | Pengawasan dosen; liveness (tambahan) | Signifikan pada MVP |
| Akses lintas kelas | RBAC + cek kepemilikan di service | Bug otorisasi |
| Penyalahgunaan PC kiosk | Token terbatas satu sesi | Frame palsu dikirim langsung ke API dengan token itu |
| Manipulasi presensi | Audit append-only, alasan koreksi | Admin DB dapat mengubah data |
| Brute force | Argon2id, rate limit, penguncian sementara | |
| Unggahan berbahaya | Batas ukuran, verifikasi isi, batas dimensi | |
| Demo tercampur produksi | DB, user, kunci, rute, build terpisah; constraint | Salah konfigurasi |

## 2. Autentikasi dan Otorisasi
- Kata sandi Argon2id, minimal 10 karakter; kata sandi awal wajib diganti.
- Access token 15 menit (usulan); refresh token 7 hari, dirotasi, disimpan sebagai hash; pemakaian ulang mencabut seluruh keluarga token.
- Access token disimpan di memori browser, bukan `localStorage`.
- Default tolak: setiap endpoint menyatakan peran yang diizinkan.

## 3. Perlindungan Data Biometrik
- Enkripsi per sampel dengan nonce acak; *associated data* = ID mahasiswa, pose, dan model, sehingga ciphertext tidak dapat dipindah antarbaris.
- Kunci 32 byte dari berkas/variabel lingkungan di luar repository; `key_version` mendukung rotasi. Kehilangan kunci berarti registrasi ulang.
- Embedding terdekripsi hanya berada di memori, dan dibersihkan saat penghapusan atau sesi ditutup.
- Gambar diproses di memori, tidak disimpan atau dicatat.

## 4. Transport dan Aplikasi
HTTPS wajib pada pilot; `localhost` untuk development. CORS hanya origin yang terdaftar. Query berparameter. Header keamanan dan CSP di reverse proxy. Pesan kesalahan tanpa stack trace. `/docs` OpenAPI dimatikan di produksi.

## 5. Privasi
- **Dasar pemrosesan:** persetujuan eksplisit, terpisah untuk `attendance` dan `research`, dapat dicabut.
- **Pemberitahuan** memuat tujuan, data yang diproses, retensi termasuk backup, pihak yang mengakses, hak subjek, dan alternatif non-biometrik.
- **Menolak tidak merugikan:** presensi manual selalu tersedia.
- **Hak subjek:** akses data sendiri, koreksi, penghapusan (FR-26).
- **Minimisasi:** tanpa foto mentah, tanpa atribut emosi/usia/jenis kelamin.
- **Anak:** di luar lingkup tanpa ketentuan tambahan.

## 6. Regulasi
UU 27/2022 berlaku untuk data biometrik sebagai data pribadi spesifik. PP 33/2026 dilaporkan mulai berlaku 16 Januari 2027 dan mengatur antara lain penilaian dampak, petugas pelindungan data, dan pemberitahuan kegagalan pelindungan data (tenggat 3×24 jam). Pasal dan penerapannya harus diverifikasi pada teks resmi bersama ahli hukum.

## 7. Insiden
Hentikan layanan terdampak → amankan log → cabut token dan rotasi kunci → nilai data terdampak → beri tahu institusi; institusi menangani pemberitahuan sesuai hukum → catat perbaikan.

## 8. Gerbang Sebelum Pilot
Sistem **belum boleh dipakai resmi** sampai semua terpenuhi: persetujuan institusi (dan etik), lisensi model dan dataset, penilaian dampak, tinjauan hukum, formulir persetujuan, alternatif non-biometrik, uji keamanan, HTTPS, backup dan pemulihan teruji, penanggung jawab insiden.
