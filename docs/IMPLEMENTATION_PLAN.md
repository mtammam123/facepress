# FacePress — Implementation Plan

Versi 0.1 · Acuan: IMPLEMENTATION_ROADMAP.md (fase dan syarat keluar)

Tujuan: tugas konkret per fase. Status dicatat di TASK_CHECKLIST.md. Pelaksanaan menunggu persetujuan dokumentasi.

## F0 Fondasi
| ID | Tugas | Selesai bila |
|---|---|---|
| F0.1 | Inisialisasi repository, `.gitignore` (model, data, `.env`) | Berkas sensitif terabaikan |
| F0.2 | Periksa `nvidia-smi`, driver, Python, Node, PostgreSQL | Tercatat di `research/reports/env.md` (aktual: Python 3.13.0) |
| F0.3 | Smoke test ONNX Runtime CUDA dan CPU; kunci versi | CPU terverifikasi; CUDA menunggu penyesuaian CUDA/ORT |
| F0.4 | Pilih model deteksi ber-landmark dan recognition; catat sumber, lisensi, SHA-256 | Rekomendasi F0.4: SCRFD-500M_KPS + MobileFaceNet@WebFace600K (`buffalo_sc`, SHA-256 terverifikasi di F1) |
| F0.5 | Ajukan persetujuan pembimbing/institusi dan konsultasi penilaian dampak | Pengajuan terkirim |

## F1 Inti CV (`backend/app/cv`)
> Status 2027-01-01: F1.1–F1.6 selesai & difinalisasi pada baseline CPU (`SCRFD-500M_KPS` + `MobileFaceNet@WebFace600K`). Laporan finalisasi: `research/reports/f1-finalization.md`. Benchmark GPU opsional menunggu pembersihan konflik `onnxruntime`/`onnxruntime-gpu` dan kecocokan CUDA/cuDNN. Judul penelitian belum diubah (menunggu persetujuan).

| ID | Tugas | Selesai bila |
|---|---|---|
| F1.1 | Antarmuka dan verifikasi hash model | Tes unit lulus |
| F1.2 | Detector: letterbox, decode, NMS, landmark | Cocok dengan implementasi referensi pada gambar uji |
| F1.3 | Cek kualitas dan jumlah wajah | Tiap kode kesalahan teruji |
| F1.4 | Alignment dan recognizer | Embedding cocok dengan referensi dalam toleransi |
| F1.5 | Matcher (T, M) | Tes kasus batas lulus |
| F1.6 | Skrip benchmark awal | Latensi, RSS, VRAM terukur |

## F2 Backend inti
| ID | Tugas | Selesai bila |
|---|---|---|
| F2.1 | Kerangka FastAPI, konfigurasi per environment, validasi start | Gagal start pada konfigurasi salah |
| F2.2 | Model dan migrasi, constraint environment | Migrasi naik/turun di database kosong |
| F2.3 | Auth, refresh, CSRF, rate limit, reset oleh admin | Tes auth lulus |
| F2.4 | RBAC dan audit log | Matriks akses dasar lulus |
| F2.5 | Kerangka React: login, layout, rute per peran, tema | Alur login berjalan |

## F3 Akademik
| ID | Tugas | Selesai bila |
|---|---|---|
| F3.1 | API mahasiswa, dosen, master akademik | CRUD teruji |
| F3.2 | Kelas, enrollment, jadwal | Kepemilikan dosen teruji |
| F3.3 | Halaman admin | Data dapat diisi dari UI |

## F4 Registrasi wajah
| ID | Tugas | Selesai bila |
|---|---|---|
| F4.1 | Consent dan pencabutan | AC-08, AC-16 |
| F4.2 | Enkripsi embedding | Tes ubah/pindah ciphertext gagal dekripsi |
| F4.3 | Alur 5 pose, konsistensi, registrasi ganda | UC-01 berjalan |
| F4.4 | Hapus dan permintaan penghapusan | AC-09, FR-26 |

## F5 Presensi
| ID | Tugas | Selesai bila |
|---|---|---|
| F5.1 | Sesi: buka, tutup, batal, tutup otomatis, TIDAK_HADIR | Tes state lulus |
| F5.2 | Token kiosk dan endpoint frame | AC-01–07, 15 |
| F5.3 | Halaman kiosk (kamera, pesan, batas 10 percobaan) | Diuji dengan webcam |
| F5.4 | Manual, koreksi, riwayat, rekap, pengaturan, audit | AC-10, AC-11 |

## F6 Demo
| ID | Tugas | Selesai bila |
|---|---|---|
| F6.1 | Database demo, seed DEMO-001 (tanpa foto), peran penguji | Instance terpisah berjalan |
| F6.2 | Endpoint demo dan jam simulasi | AC-12, AC-14 |
| F6.3 | Halaman demo dan build mode demo | AC-13, AC-17; halaman absen di build produksi |

## F7 Tambahan (setelah MVP lulus)
| ID | Tugas | Selesai bila |
|---|---|---|
| F7.1 | Liveness toleh, mode observe lalu enforce | AC-18 |
| F7.2 | Ekspor PDF/Excel | Isi cocok dengan rekap |
| F7.3 | Dashboard | Angka cocok dengan data |

## F8 Evaluasi
| ID | Tugas | Selesai bila |
|---|---|---|
| F8.1 | Kumpulkan data (setelah persetujuan) | Manifest dan consent lengkap |
| F8.2 | Kalibrasi T, M | Konfigurasi dibekukan |
| F8.3 | FAR/FRR/TAR/ROC, FPIR/FNIR, mAP | Laporan dengan jumlah sampel |
| F8.4 | Latensi, memori, spoofing | Laporan |
| F8.5 | UAT dan pembaruan USER_MANUAL | Temuan tercatat |
