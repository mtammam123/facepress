# FacePress — Testing Plan

Versi 0.2 (sinkronisasi pasca-F1 & Tahap 1) · 2 Januari 2027 · Acuan: PROJECT_REQUIREMENTS.md (AC, NFR)

Tujuan: menetapkan apa yang diuji, caranya, dan syarat lulus.

## 1. Status Pengujian Saat Ini
- **F1 (Inti CV `backend/app/cv/`):** sudah berjalan dan teruji.
  - Environment verifikasi lengkap (`backend/.venv` dengan `insightface`): **`58 passed, 2 warnings`**.
  - Environment bersih CPU baseline (`requirements-dev.txt` tanpa `insightface`): **`52 passed, 6 skipped`** (6 tes perbandingan referensi dilewati eksplisit via `pytest.importorskip`).
  - `ruff check` dan `ruff format --check`: **bersih**.
  - `mypy`: terkonfigurasi di `backend/pyproject.toml` dan workflow CI Linux (`.github/workflows/backend-ci.yml`); pada mesin Windows lokal diblokir kebijakan Windows Application Control terhadap DLL `mypyc`.
- **F2–F8 (API, database, frontend, evaluasi akurasi ilmiah):** belum diimplementasikan / belum diuji.

## 2. Tingkat Pengujian
| Tingkat | Cakupan | Alat |
|---|---|---|
| Unit | Kualitas, alignment, decode SCRFD, matcher T/M, validasi model & SHA-256; aturan status, enkripsi, izin (F2+) | pytest |
| Integrasi | Repository dan API dengan PostgreSQL uji (bukan SQLite) | pytest + httpx |
| CV | Bentuk output, alignment, decoding SCRFD, kesetaraan terhadap referensi InsightFace (`@pytest.mark.reference`) | pytest (`integration`, `reference`) |
| Static Analysis | Linting, formatting, dan static type checking | Ruff, Mypy (CI Linux) |
| Frontend | Komponen penting dan alur kamera | alat ditetapkan di Fase 2 (usulan Vitest) |
| Sistem/UAT | Alur penuh di laptop target | skenario manual |
| Keamanan | RBAC, validasi unggahan, token | pytest + pemeriksaan manual |
| Performa | NFR-01–03, 06, 10 | `backend/benchmark_cv.py` & skrip benchmark F8 |

Tes unit dan integrasi API memakai recognizer palsu yang deterministik (hanya di folder tes) agar tidak memerlukan model atau data wajah. Tes yang memerlukan model (`backend/models/`) atau paket opsional (`insightface`) dilewati dengan alasan jelas bila tidak tersedia; "dilewati" tidak dilaporkan sebagai lulus. Repository tidak memuat foto wajah.

## 3. Kasus Uji Penerimaan (Target F2–F6)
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

## 4. Kasus Tambahan
- Margin: dua kandidat berdekatan → `UNKNOWN_FACE`.
- Galeri hanya berisi peserta kelas sesi.
- Tutup sesi: TIDAK_HADIR dibuat, IZIN/SAKIT tidak tertimpa.
- Unggahan: > 5 MB, tipe palsu, berkas rusak, dimensi ekstrem.
- Token kiosk ditolak di endpoint lain dan setelah sesi ditutup.
- Log tidak memuat gambar, embedding, kata sandi, atau token.

## 5. Lingkungan dan Data
Database uji `facepress_test` (`APP_ENV=test`), dibuat dan dihapus oleh tes. Data identitas sintetis. Evaluasi akurasi ilmiah (`FAR/FRR/TAR/ROC/mAP/FPIR`) mengikuti RESEARCH_METHODOLOGY.md, bukan bagian dari tes otomatis.

## 6. Syarat Lulus MVP
- Semua tes AC-01 s.d. AC-17 (kecuali yang hanya untuk FR tambahan) lulus.
- Cakupan logika presensi ≥ 80% (NFR-09).
- Tidak ada cacat kritis atau tinggi terbuka.
- Benchmark dan evaluasi dilaporkan apa adanya, termasuk target yang tidak tercapai.

## 7. Pencatatan
Seluruh laporan pengujian dan evaluasi disimpan terpusat di **`research/reports/`** (memuat tanggal, commit, lingkungan, perintah, dan hasil lulus/gagal/dilewati).
