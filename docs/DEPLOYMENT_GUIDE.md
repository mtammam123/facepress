# FacePress — Deployment Guide

Versi 0.1 · Acuan: SYSTEM_ARCHITECTURE.md bagian 8–9

Tujuan: cara menjalankan tiap environment. **Status: rancangan.** Aplikasi belum ada, sehingga perintah di sini belum diuji; perbarui setelah implementasi. Penyiapan alat development ada di DEVELOPMENT_GUIDE.md.

## 1. Environment
| | development | demo | test | production |
|---|---|---|---|---|
| Database | `facepress` | `facepress_demo` | `facepress_test` | `facepress` di server |
| Port API | 8000 | 8001 | – | di belakang proxy |
| Berkas env | `.env.development` | `.env.demo` | `.env.test` | secret server |
| Rute demo | tidak | ya | sesuai tes | tidak |
| HTTPS | localhost | localhost | – | wajib |

`facepress` di laptop hanya berisi data development, bukan data mahasiswa resmi.

## 2. Variabel Konfigurasi
| Variabel | Keterangan | Demo vs produksi |
|---|---|---|
| `APP_ENV` | development, demo, test, production | berbeda |
| `DATABASE_URL` | koneksi dengan user khusus environment | berbeda |
| `JWT_SECRET` | rahasia token | **wajib berbeda** |
| `EMBEDDING_KEY` | kunci AES 32 byte (base64) | **wajib berbeda** |
| `CORS_ORIGINS` | origin frontend | berbeda |
| `MODEL_DIR` | folder model | boleh sama (hanya baca) |
| `ORT_PROVIDER` | auto, cuda, cpu | sama |
| `LIVENESS_MODE` | off, observe, enforce | demo selalu off |
| `INSTITUTION_TZ` | default `Asia/Jakarta` | sama |

Toleransi, `T`, `M`, dan retensi disimpan di tabel `settings`. Laptop di zona WIB cocok dengan default; sesuaikan untuk institusi lain. Berkas `.env*` tidak di-commit; hanya `.env.example` tanpa nilai rahasia.

Aplikasi harus **gagal start** bila rahasia kosong, atau nama database tidak sesuai `APP_ENV`.

## 3. Menjalankan di Laptop (Windows 11, rencana)
```powershell
# backend (satu instance saja)
cd backend; .\.venv\Scripts\Activate.ps1
$env:APP_ENV="development"
alembic upgrade head
uvicorn app.main:app --port 8000 --workers 1

# frontend
cd frontend; npm run dev
```
Demo: hentikan backend development, set `APP_ENV=demo`, jalankan di port 8001, lalu `npm run dev -- --mode demo`.

## 4. Pilot Kampus (rencana, terkunci)
Prasyarat: seluruh gerbang SECURITY_AND_PRIVACY.md bagian 8.

- Reverse proxy HTTPS, container FastAPI, PostgreSQL, file statis React build produksi.
- Docker Compose disiapkan saat pilot disetujui. Database tidak diekspos ke jaringan publik.
- Spesifikasi server ditentukan dari benchmark dan beban puncak.
- Backup harian terenkripsi (`pg_dump`), kunci disimpan terpisah, pemulihan diuji sebelum dipakai.
- Rilis: backup → migrasi → deploy → `/health` → uji asap. Gagal: kembalikan image dan database.
- Demo tidak di-deploy.
