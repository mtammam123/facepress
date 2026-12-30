# FacePress — Testing Plan

Versi 0.1 · Acuan: PROJECT_REQUIREMENTS.md (AC, NFR)

Tujuan: menetapkan apa yang diuji, caranya, dan syarat lulus. **Belum ada pengujian yang dijalankan.**

## 1. Tingkat Pengujian
| Tingkat | Cakupan | Alat |
|---|---|---|
| Unit | Aturan status, keputusan T/M, kualitas, enkripsi, izin | pytest |
| Integrasi | Repository dan API dengan PostgreSQL uji (bukan SQLite) | pytest + httpx |
| CV | Bentuk output, alignment, kesetaraan `.pt`/ONNX, CPU/GPU | pytest, bertanda `model` |
| Frontend | Komponen penting dan alur kamera | alat ditetapkan di Fase 2 (usulan Vitest) |
| Sistem/UAT | Alur penuh di laptop target | skenario manual |
| Keamanan | RBAC, validasi unggahan, token | pytest + pemeriksaan manual |
| Performa | NFR-01–03, 06, 10 | skrip benchmark |

Tes unit dan integrasi memakai recognizer palsu yang deterministik (hanya di folder tes) agar tidak memerlukan model atau data wajah. Tes yang memerlukan model atau foto dilewati dengan alasan jelas bila berkas tidak ada; "dilewati" tidak dilaporkan sebagai lulus. Repository tidak memuat foto wajah.

## 2. Kasus Uji Penerimaan
| ID | AC | Cara | Jenis |
|---|---|---|---|
| TC-01, 02 | AC-01, 02 | Jam terkontrol, termasuk tepat di batas toleransi | Integrasi |
| TC-03 | AC-03 | Dua permintaan paralel untuk orang yang sama | Integrasi |
| TC-04–06 | AC-04–06 | Recognizer palsu dan gambar uji | Integrasi + manual |
| TC-07 | AC-07 | Sesi ditutup dan lewat waktu | Integrasi |
| TC-08 | AC-08 | Registrasi tanpa consent | Integrasi |
| TC-09, 16 | AC-09, 16 | Hapus/cabut lalu kenali ulang (cache ikut bersih) | Integrasi |
| TC-10 | AC-10 | Matriks peran × endpoint | Keamanan |
| TC-11 | AC-11 | Koreksi dan baca riwayat | Integrasi |
| TC-12–14 | AC-12–14 | Instance demo; unggah, ubah nama file | Manual + integrasi |
| TC-13b | AC-13 | Daftar rute produksi tidak memuat `/demo` | Integrasi |
| TC-15 | AC-15 | Matikan database | Integrasi |
| TC-17 | AC-17 | `INSERT` langsung ke database uji berskema produksi | Integrasi |
| TC-18 | AC-18 | Hanya bila FR-22 dikerjakan | Integrasi + manual |

## 3. Kasus Tambahan
- Margin: dua kandidat berdekatan → `UNKNOWN_FACE`.
- Galeri hanya berisi peserta kelas sesi.
- Tutup sesi: TIDAK_HADIR dibuat, IZIN/SAKIT tidak tertimpa.
- Unggahan: > 5 MB, tipe palsu, berkas rusak, dimensi ekstrem.
- Token kiosk ditolak di endpoint lain dan setelah sesi ditutup.
- Log tidak memuat gambar, embedding, kata sandi, atau token.

## 4. Lingkungan dan Data
Database uji `facepress_test` (`APP_ENV=test`), dibuat dan dihapus oleh tes. Data identitas sintetis. Evaluasi akurasi mengikuti RESEARCH_METHODOLOGY.md, bukan bagian dari tes otomatis.

## 5. Syarat Lulus MVP
- Semua tes AC-01 s.d. AC-17 (kecuali yang hanya untuk FR tambahan) lulus.
- Cakupan logika presensi ≥ 80% (NFR-09).
- Tidak ada cacat kritis atau tinggi terbuka.
- Benchmark dan evaluasi dilaporkan apa adanya, termasuk target yang tidak tercapai.

## 6. Pencatatan
Setiap laporan memuat tanggal, commit, lingkungan, perintah, dan hasil (lulus/gagal/dilewati) di `research/reports/`.
