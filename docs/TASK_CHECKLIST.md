# FacePress — Task Checklist

Versi 0.1 · Rincian dan kriteria selesai: IMPLEMENTATION_PLAN.md

Tujuan: melacak kemajuan. Centang hanya setelah diverifikasi; tulis tanggal dan bukti di belakang item.

## Gerbang awal
- [ ] Dokumentasi ditinjau dan disetujui pemilik proyek
- [ ] Keputusan terbuka dijawab (README.md)

## F0 Fondasi
- [x] F0.1 Inisialisasi repository, `.gitignore` (model, data, `.env`) — 2026-12-30: commit `58fec9b`, `.gitignore` cakupan sensitif
- [x] F0.2 Periksa `nvidia-smi`, driver, Python 3.12, Node, PostgreSQL — 2026-12-30: tercatat di `research/reports/env.md`
- [ ] F0.3 Smoke test ONNX Runtime CUDA dan CPU; kunci versi
- [ ] F0.4 Pilih weight YOLOv8n-face ber-landmark dan `w600k_r50`; catat sumber, lisensi, SHA-256
- [ ] F0.5 Ajukan persetujuan pembimbing/institusi dan konsultasi penilaian dampak

## F1 Inti CV (`backend/app/cv`)
- [ ] F1.1 Antarmuka dan verifikasi hash model
- [ ] F1.2 Detector: letterbox, decode, NMS, landmark
- [ ] F1.3 Cek kualitas dan jumlah wajah
- [ ] F1.4 Alignment dan recognizer
- [ ] F1.5 Matcher (T, M)
- [ ] F1.6 Skrip benchmark awal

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
