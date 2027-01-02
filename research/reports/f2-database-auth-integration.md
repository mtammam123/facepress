# FacePress — Laporan Integrasi Database & Autentikasi (F2.2–F2.4)

Tanggal: 2 Januari 2027  
Lingkungan: Windows 11, Python `3.13.0` (`backend/.venv` bersih), FastAPI `0.170.9`, SQLAlchemy `2.1.10`, Alembic `1.20.1`, PostgreSQL `18.1` (service aktif di `localhost:5432`)

---

## 1. Ringkasan Eksekutif

Integrasi migrasi Alembic awal (22 tabel + constraint environment `ck_source_env`), endpoint HTTP autentikasi (`/api/v1/auth/*`), integrasi RBAC (`require_roles`), serta endpoint read-only audit log (`/api/v1/audit-logs`) telah selesai diimplementasikan dan diverifikasi melalui unit test, API test, dan pemeriksaan SQL offline Alembic.

| Fase | Status | Bukti |
|---|---|---|
| FASE A – PostgreSQL & Alembic | ⚠️ Migrasi & SQL offline lulus; **migrasi live belum diuji** | `0001_initial_schema.py`, offline DDL `test` & `demo` lulus; `psql` membutuhkan password untuk koneksi live |
| FASE B – Authentication HTTP | ✅ Selesai & teruji | `schemas/auth.py`, `services/auth_service.py`, `api/auth.py` (login, refresh, logout, me) |
| FASE C – RBAC & Audit Integration | ✅ Selesai & teruji | `api/deps.py`, `api/audit.py` (read-only, khusus `super_admin`) |
| FASE D – Testing | ✅ Lulus | `130 passed, 7 skipped, 1 warning in 9.32s` |
| FASE E – Dokumentasi & Git | ✅ Selesai | Laporan ini + commit terpisah tanpa push |

---

## 2. FASE A — Audit ORM & Migrasi Alembic

### 2.1 Temuan Bug ORM yang Diperbaiki
1. **`uq_users_username_lower` (`backend/app/models/identity.py`):** sebelumnya menggunakan `func.lower("username")` yang terkompilasi sebagai literal string `lower('username')` pada DDL PostgreSQL. Diperbaiki menjadi `text("lower(username)")` sehingga terkompilasi benar:
   ```sql
   CREATE UNIQUE INDEX uq_users_username_lower ON users (lower(username))
   ```
2. **`RefreshToken.created_at` (`backend/app/models/identity.py`):** sebelumnya hanya memiliki `server_default=func.now()` tanpa `default=utcnow`, sehingga gagal pada insert SQLite in-memory di unit/API test. Ditambahkan `default=utcnow` agar konsisten dengan `TimestampMixin` dan `CreatedAtMixin`.

### 2.2 Migrasi Awal (`backend/alembic/versions/0001_initial_schema.py`)
- Mencakup seluruh **22 tabel** sesuai `docs/DATABASE_DESIGN.md`:
  `users`, `refresh_tokens`, `faculties`, `study_programs`, `academic_years`, `semesters`, `students`, `lecturers`, `courses`, `classes`, `enrollments`, `schedules`, `models`, `consents`, `face_enrollments`, `face_samples`, `deletion_requests`, `attendance_sessions`, `attendances`, `attendance_corrections`, `audit_logs`, `settings`.
- Menyertakan seluruh partial unique index (`uq_active_session`, `uq_active_consent`, `uq_active_enrollment`, `uq_users_username_lower`), unique constraint, foreign key (`RESTRICT` / `CASCADE` / `SET NULL`), dan `CHECK` constraint.
- Menerapkan constraint environment **`ck_source_env`** secara otomatis berdasarkan `APP_ENV`:
  - `demo`: `CHECK (source = 'upload_simulation')`
  - `development` / `test` / `production`: `CHECK (source IN ('live_camera', 'manual', 'system'))`
- Verifikasi SQL offline (`alembic upgrade head --sql` untuk `test` dan `demo`) **berhasil** (termasuk verifikasi `CONSTRAINT ck_source_env CHECK (source = 'upload_simulation')` pada `demo`).

### 2.3 Status Koneksi PostgreSQL Live
- `D:\SoftWare\pbss\bin\pg_isready.exe -h localhost -p 5432` (di luar sandbox): **`localhost:5432 - accepting connections`**.
- `psql -U postgres -w -c "\l"`: gagal karena **`fe_sendauth: no password supplied`** (tidak ada file `.env` maupun kredensial PostgreSQL yang tersedia).
- **Klaim jujur:** migrasi live PostgreSQL (`upgrade`/`downgrade`/`upgrade`) **BELUM dijalankan** dan tidak diklaim berhasil. Tes live sudah disiapkan di `backend/tests/test_f2_postgres_integration.py` dan secara eksplisit **dilewati (`SKIPPED`)** sampai `FACEPRESS_TEST_DATABASE_URL` diset.

### 2.4 Instruksi Menjalankan Migrasi Live Secara Lokal
```powershell
cd backend
$env:APP_ENV="test"
$env:DATABASE_URL="postgresql+psycopg://USER:PASSWORD@localhost:5432/facepress_test"
$env:JWT_SECRET="ganti-dengan-minimal-32-karakter-acak"
$env:EMBEDDING_KEY="AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=" # ganti dengan kunci base64 32 byte

# Uji migrasi naik, turun, lalu naik ulang
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic downgrade base
.\.venv\Scripts\python.exe -m alembic upgrade head

# Jalankan integration test PostgreSQL nyata
$env:FACEPRESS_TEST_DATABASE_URL=$env:DATABASE_URL
.\.venv\Scripts\python.exe -m pytest tests\test_f2_postgres_integration.py -v
```

---

## 3. FASE B — Authentication HTTP

Endpoint baru di `backend/app/api/auth.py` (didaftarkan pada prefix `/api/v1/auth`):

| Method | Path | Mekanisme Keamanan |
|---|---|---|
| `POST` | `/api/v1/auth/login` | Rate limited (`SlidingWindowRateLimiter`), verifikasi password Argon2id, terbitkan JWT access token + cookie `HttpOnly; SameSite=Strict` (`refresh_token`) + cookie `csrf_token`, catat audit log (`auth.login` / `auth.login_failed`). |
| `POST` | `/api/v1/auth/refresh` | Wajib double-submit `X-CSRF-Token`, rotasi refresh token (hash SHA-256 disimpan di DB), **deteksi reuse** token lama yang langsung mencabut seluruh `family_id` dan mencatat `auth.refresh_reuse_detected`. |
| `POST` | `/api/v1/auth/logout` | Wajib double-submit `X-CSRF-Token`, cabut seluruh keluarga sesi refresh token, hapus cookie, catat `auth.logout`. |
| `GET` | `/api/v1/auth/me` | Wajib `Authorization: Bearer <access token>`, mengembalikan `UserPublic` **tanpa `password_hash`**. |

- Cookie diset `secure=True` pada `APP_ENV=production` dan `path="/api/v1/auth"`.
- Seluruh operasi DB memakai transaksi eksplisit (`session.commit()`).
- Tidak ada `password_hash`, `embedding`, atau raw refresh token yang dikembalikan di respons maupun dicatat di audit log.

---

## 4. FASE C — RBAC & Audit Integration

- `backend/app/api/deps.py`:
  - `get_db`, `get_auth_service`, `extract_bearer_token`, `get_current_user`, dan factory `require_roles(*allowed_roles)`.
  - Error terstandar (`401 TOKEN_EXPIRED`, `403 FORBIDDEN`) menggunakan format JSON `{"error": {"code", "message", "details"}, "request_id"}`.
- `backend/app/api/audit.py`:
  - `GET /api/v1/audit-logs?page=1&page_size=20` khusus `super_admin`.
  - Tidak ada endpoint `POST`/`PUT`/`PATCH`/`DELETE` sehingga audit log bersifat **read-only / append-only** melalui API (diverifikasi mengembalikan HTTP `405`/`404`).

---

## 5. FASE D — Hasil Pengujian & Kualitas Kode

| Pemeriksaan | Hasil Aktual |
|---|---|
| `ruff check app tests alembic benchmark_cv.py smoke_test.py` | **`All checks passed!`** |
| `ruff format --check app tests alembic benchmark_cv.py smoke_test.py` | **`50 files already formatted`** |
| `pip check` | **`No broken requirements found.`** |
| `pytest` (dari `backend/`) | **`130 passed, 7 skipped, 1 warning in 9.32s`** |

Rincian `7 skipped`:
- 6 tes referensi opsional `insightface` (`backend/.venv` bersih CPU baseline).
- 1 tes migrasi PostgreSQL live (`test_f2_postgres_integration.py`, menunggu `FACEPRESS_TEST_DATABASE_URL`).

Rincian `1 warning`:
- `StarletteDeprecationWarning` dari `fastapi/testclient.py` (`httpx` vs `httpx2`).

Catatan uji F2.3–F2.4:
- `test_f2_auth_api.py` (8 tes API lengkap: login sukses/`/me`, password salah & akun nonaktif, rate limit `429`, token invalid/expired `401`, refresh rotasi + CSRF `403` + deteksi reuse pencabutan keluarga token, logout revokasi sesi, refresh token kedaluwarsa, RBAC audit log read-only `401`/`403`/`200`/`405`).
- Tidak ada regresi pada seluruh tes F1 (CV) maupun F2.1–F2.2.

---

## 6. Kendala & Masalah yang Belum Terselesaikan

1. **Kredensial PostgreSQL lokal tidak tersedia:** migrasi live `alembic upgrade/downgrade/upgrade` pada `facepress_test` perlu dijalankan secara lokal oleh pemilik proyek menggunakan instruksi pada bagian 2.4.
2. **Endpoint manajemen akun (`/users`, `/auth/change-password`, `/users/{id}/reset-password`)** dan **kerangka frontend React (F2.5)** belum dibuat.
3. **Modul CV F1 & judul penelitian** tidak diubah. Tidak ada data wajah nyata yang dikumpulkan, dan backup `backend/.venv-verify` tetap utuh.

---

## 7. Rekomendasi Subfase Berikutnya

1. Jalankan perintah migrasi live pada bagian 2.4 terhadap `facepress_test` untuk menutup status live F2.2.
2. Lanjutkan sisa F2.3–F2.4: `/auth/change-password`, CRUD `/users`, dan `/users/{id}/reset-password` (dengan audit & RBAC).
3. Mulai **F2.5** (kerangka React + Vite + Tailwind 4: login, layout, rute per peran, tema) setelah persetujuan.
