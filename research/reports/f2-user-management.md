# FacePress — Laporan F2 Database Live Validation & User Management

Tanggal: 2 Januari 2027  
Lingkungan: Windows 11, Python `3.13.0` (`backend/.venv`), FastAPI `0.170.9`, SQLAlchemy `2.1.10`, Alembic `1.20.1`

---

## 1. FASE A — Status PostgreSQL Live Validation

- `FACEPRESS_TEST_DATABASE_URL`: **belum diset** (`False`).
- File `.env*` di `backend/`: hanya `.env.example` (tidak ada kredensial database lokal).
- Status service (`pg_isready`, dicek di luar sandbox sebelumnya): `localhost:5432 - accepting connections`.
- Status autentikasi (`psql -U postgres -w`): gagal `fe_sendauth: no password supplied`.
- **Tidak ada password yang ditebak atau dicetak, dan autentikasi PostgreSQL tidak diubah.**
- **Status migrasi live:** **BELUM dijalankan** dan tidak diklaim berhasil. Tes `test_f2_postgres_integration.py` tetap di-skip secara eksplisit (`SKIPPED`) sampai `FACEPRESS_TEST_DATABASE_URL` disediakan.

Instruksi eksekusi lokal tetap tersedia di `research/reports/f2-database-auth-integration.md` bagian 2.4.

---

## 2. FASE B — Manajemen Pengguna (`/api/v1/users`)

Diimplementasikan mengikuti `api → services → repositories` tanpa impor FastAPI di service:
- Schema: `backend/app/schemas/users.py`
- Repository: `backend/app/repositories/user_repo.py`
- Service: `backend/app/services/user_service.py`
- Router HTTP: `backend/app/api/users.py` (didaftarkan di `app/api/router.py`)

| Method | Path | Hak Akses (RBAC) | Perilaku |
|---|---|---|---|
| `GET` | `/api/v1/users` | SA (semua peran produksi), AA (`lecturer`/`student` saja) | Pagination (`page`, `page_size`), filter (`role`, `is_active`, `q` username). |
| `GET` | `/api/v1/users/{id}` | SA (semua), AA (`lecturer`/`student` saja) | Tanpa `password_hash`. |
| `POST` | `/api/v1/users` | SA (semua peran produksi), AA (`lecturer`/`student` saja) | Validasi panjang password ≥ 10, username tanpa spasi, unik case-insensitive (`409 IN_USE`), `201 Created`, audit `user.created`. |
| `PATCH` | `/api/v1/users/{id}` | SA (semua), AA (`lecturer`/`student` saja, cegah eskalasi peran) | Cek duplikasi username, cegah nonaktif diri sendiri (`409`), cabut sesi bila dinonaktifkan, audit `user.updated`. |
| `DELETE` | `/api/v1/users/{id}` | SA (semua), AA (`lecturer`/`student` saja) | **Soft delete** (`is_active=False`) + cabut seluruh refresh token aktif, cegah nonaktif diri sendiri (`409`), audit `user.deactivated`. |

---

## 3. FASE C — Password Management

| Method | Path | Hak Akses | Perilaku |
|---|---|---|---|
| `POST` | `/api/v1/auth/change-password` | Semua pengguna terautentikasi | Verifikasi `old_password` (Argon2id), validasi panjang ≥ 10 dan berbeda dari lama, hapus `must_change_password`, cabut seluruh refresh token, hapus cookie auth, audit `auth.change_password` (tanpa password plaintext). |
| `POST` | `/api/v1/users/{id}/reset-password` | SA (semua), AA (`lecturer`/`student` saja) | Terima `temporary_password` opsional atau auto-generate, set `must_change_password=True`, cabut seluruh refresh token, audit `user.password_reset` (tanpa password plaintext). |

---

## 4. FASE D — Hasil Pengujian Aktual

- `ruff check app tests alembic benchmark_cv.py smoke_test.py`: **`All checks passed!`**
- `ruff format --check app tests alembic benchmark_cv.py smoke_test.py`: **`55 files already formatted`**
- `pip check`: **`No broken requirements found.`**
- `pytest` (dari `backend/`): **`134 passed, 7 skipped, 1 warning`**
  - Tes baru `backend/tests/test_f2_users_api.py` (4 skenario menyeluruh):
    1. CRUD pengguna, username duplikat case-insensitive (`409`), username berspasi (`422`), pagination/filter/search, soft delete + pencabutan sesi, audit log.
    2. Batas RBAC (`lecturer` → `403`, `academic_admin` hanya melihat `lecturer`/`student`, larangan eskalasi peran, larangan `super_admin` menonaktifkan diri sendiri `409`).
    3. `change-password` (password lama salah `401`, sama `422`, sukses cabut sesi + login ulang pakai password baru + tanpa password di audit log).
    4. `reset-password` (RBAC `403`, auto-generate temporary password, `must_change_password=True`, cabut sesi, tanpa password di audit log).
  - `7 skipped`: 6 tes referensi opsional `insightface` + 1 tes PostgreSQL live (`test_f2_postgres_integration.py`).
  - Tidak ada regresi pada tes F1 maupun F2 sebelumnya.

---

## 5. Kendala & Rekomendasi Sebelum F2.5 (Frontend React)

1. **PostgreSQL live validation (`FACEPRESS_TEST_DATABASE_URL`)** masih menunggu kredensial lokal untuk menutup verifikasi `alembic upgrade/downgrade/upgrade`.
2. **Backend inti F2.1–F2.4** (foundation, skema 22 tabel, auth + refresh/CSRF/rate-limit, RBAC, audit read-only, users CRUD, change/reset password) sudah siap digunakan sebagai kontrak API oleh **F2.5 (Frontend React + Vite + Tailwind 4)**.
3. **Tidak ada frontend, F3, perubahan model CV F1, perubahan judul penelitian, maupun `git push` yang dilakukan.** Backup `backend/.venv-verify` tetap utuh.
