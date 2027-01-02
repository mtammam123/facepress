# FacePress — Task Checklist

Versi 0.1 · Rincian dan kriteria selesai: IMPLEMENTATION_PLAN.md

Tujuan: melacak kemajuan. Centang hanya setelah diverifikasi; tulis tanggal dan bukti di belakang item.

## Gerbang awal
- [ ] Dokumentasi ditinjau dan disetujui pemilik proyek
- [ ] Keputusan terbuka dijawab (README.md)

## F0 Fondasi
- [x] F0.1 Inisialisasi repository, `.gitignore` (model, data, `.env`) — 2026-12-30: commit `58fec9b`, `.gitignore` cakupan sensitif
- [x] F0.2 Periksa `nvidia-smi`, driver, Python, Node, PostgreSQL — 2026-12-30: tercatat di `research/reports/env.md` (aktual: Python 3.13.0)
- [ ] F0.3 Smoke test ONNX Runtime CUDA dan CPU; kunci versi (CPU terverifikasi; CUDA menunggu penyesuaian CUDA/ORT)
- [x] F0.4 Pilih model deteksi ber-landmark dan recognition; catat sumber, lisensi, SHA-256 — rekomendasi F0.4 (`SCRFD-500M_KPS` + `MobileFaceNet@WebFace600K`), SHA-256 terverifikasi di F1 (`buffalo_sc.zip`)
- [ ] F0.5 Ajukan persetujuan pembimbing/institusi dan konsultasi penilaian dampak

## F1 Inti CV (`backend/app/cv`)
- [x] F1.1 Antarmuka dan verifikasi hash model — 2027-01-01: `interface.py`, `model_utils.py`, `exceptions.py`, `config.py`; 14/14 tes lulus
- [x] F1.2 Detector: letterbox, decode, NMS, landmark — 2027-01-01: `detector.py` (SCRFD-500M_KPS); cocok referensi pada 6 wajah `t1.jpg`
- [x] F1.3 Cek kualitas dan jumlah wajah — 2027-01-01: `quality.py` (6 aspek, 10 kode error); 14/14 tes lulus
- [x] F1.4 Alignment dan recognizer — 2027-01-01: `alignment.py` & `recognizer.py` (`w600k_mbf.onnx`); identik vs `norm_crop`, cosine > 0,99999 vs `ArcFaceONNX`
- [x] F1.5 Matcher (T, M) — 2027-01-01: `matcher.py` (nilai sementara T=0,40, M=0,05, `calibrated=False`); 10/10 tes lulus
- [x] F1.6 Skrip benchmark awal — 2027-01-01: `backend/benchmark_cv.py`; CPU p95 223,47 ms, peak RSS 192 MiB; finalisasi di `research/reports/f1-finalization.md`

## F2 Backend inti
- [ ] F2.1 Kerangka FastAPI, konfigurasi per environment, validasi start
- [ ] F2.2 Model dan migrasi, constraint environment
- [ ] F2.3 Auth, refresh, CSRF, rate limit, reset oleh admin
- [ ] F2.4 RBAC dan audit log
- [ ] F2.5 Kerangka React: login, layout, rute per peran, tema

## F3 Akademik
- [ ] F3.1 API mahasiswa, dosen, master akademik
- [ ] F3.2 Kelas, enrollment, jadwal
- [ ] F3.3 Halaman admin

## F4 Registrasi wajah
- [ ] F4.1 Consent dan pencabutan
- [ ] F4.2 Enkripsi embedding
- [ ] F4.3 Alur 5 pose, konsistensi, registrasi ganda
- [ ] F4.4 Hapus dan permintaan penghapusan

## F5 Presensi
- [ ] F5.1 Sesi: buka, tutup, batal, tutup otomatis, TIDAK_HADIR
- [ ] F5.2 Token kiosk dan endpoint frame
- [ ] F5.3 Halaman kiosk (kamera, pesan, batas 10 percobaan)
- [ ] F5.4 Manual, koreksi, riwayat, rekap, pengaturan, audit

## F6 Demo
- [ ] F6.1 Database demo, seed DEMO-001 (tanpa foto), peran penguji
- [ ] F6.2 Endpoint demo dan jam simulasi
- [ ] F6.3 Halaman demo dan build mode demo

## F7 Tambahan (setelah MVP lulus)
- [ ] F7.1 Liveness toleh, mode observe lalu enforce
- [ ] F7.2 Ekspor PDF/Excel
- [ ] F7.3 Dashboard

## F8 Evaluasi
- [ ] F8.1 Kumpulkan data (setelah persetujuan)
- [ ] F8.2 Kalibrasi T, M
- [ ] F8.3 FAR/FRR/TAR/ROC, FPIR/FNIR, mAP
- [ ] F8.4 Latensi, memori, spoofing
- [ ] F8.5 UAT dan pembaruan USER_MANUAL
