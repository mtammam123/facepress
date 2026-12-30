# FacePress — API Specification

Versi 0.1 · Base path `/api/v1` · Acuan: SRS.md, DATABASE_DESIGN.md

Tujuan: kontrak REST antara frontend dan backend. Skema rinci akan dihasilkan OpenAPI dari kode dan harus sesuai dokumen ini.

## 1. Konvensi
- JSON; unggahan gambar `multipart/form-data` (JPEG/PNG, maks 5 MB). Waktu ISO 8601 UTC.
- Autentikasi `Authorization: Bearer <access token>`. Refresh token di cookie `HttpOnly; Secure; SameSite=Strict`; `refresh` dan `logout` mensyaratkan header `X-CSRF-Token`.
- Daftar: `?page=1&page_size=20` (maks 100) → `{"items":[],"page":1,"page_size":20,"total":0}`.
- CRUD standar: `GET /x`, `POST /x` (201), `GET /x/{id}`, `PATCH /x/{id}`, `DELETE /x/{id}` (204; 409 `IN_USE` bila masih dirujuk).
- Kesalahan:
```json
{"error": {"code": "SESSION_EXPIRED", "message": "Sesi presensi tidak aktif", "details": null}, "request_id": "..."}
```

Peran: **SA** Super Admin, **AA** Admin Akademik, **D** Dosen (kelas sendiri), **M** Mahasiswa (data sendiri), **K** token kiosk.

## 2. Endpoint

### Autentikasi dan akun
| Method | Path | Peran | Keterangan |
|---|---|---|---|
| POST | `/auth/login` | publik | Rate limited |
| POST | `/auth/refresh` | cookie | Rotasi token |
| POST | `/auth/logout` | semua | |
| POST | `/auth/change-password` | semua | |
| GET | `/auth/me` | semua | |
| CRUD | `/users` | SA; AA (dosen/mahasiswa) | |
| POST | `/users/{id}/reset-password` | SA, AA | Kata sandi sementara |

### Data akademik
| Method | Path | Peran |
|---|---|---|
| CRUD | `/students`, `/lecturers`, `/faculties`, `/study-programs`, `/academic-years`, `/semesters`, `/courses`, `/classes`, `/schedules` | SA, AA (tulis); D, M membaca data terkait dirinya |
| GET/POST | `/classes/{id}/enrollments` | SA, AA (D membaca) |
| DELETE | `/classes/{id}/enrollments/{student_id}` | SA, AA |

### Persetujuan dan registrasi wajah
| Method | Path | Peran | Keterangan |
|---|---|---|---|
| GET/POST | `/students/{id}/consents` | AA | |
| POST | `/consents/{id}/withdraw` | AA | Menghapus embedding |
| GET | `/students/{id}/face` | AA | Status, tanggal, model; **tanpa embedding** |
| POST | `/students/{id}/face/enrollments` | AA | Buat draft; 409 `CONSENT_REQUIRED` |
| POST | `/face/enrollments/{id}/samples` | AA | `image`, `pose` |
| POST | `/face/enrollments/{id}/complete` | AA | Cek 5 pose, konsistensi, registrasi ganda |
| DELETE | `/students/{id}/face` | SA, AA | Hapus permanen |
| POST | `/me/face/deletion-requests` | M | FR-26 |
| GET/PATCH | `/face/deletion-requests`, `/face/deletion-requests/{id}` | SA, AA | |

### Sesi dan presensi
| Method | Path | Peran | Keterangan |
|---|---|---|---|
| GET/POST | `/sessions` | AA, D | |
| GET | `/sessions/{id}` | AA, D | |
| POST | `/sessions/{id}/open`, `/close`, `/cancel` | AA, D | |
| POST | `/sessions/{id}/kiosk-token` | AA, D | Berlaku sampai sesi berakhir; dicabut saat ditutup |
| POST | `/kiosk/frames` | K | Satu frame |
| GET | `/sessions/{id}/attendances` | AA, D, SA | |
| PUT | `/sessions/{id}/attendances/{student_id}` | AA, D | Manual: HADIR, TERLAMBAT, IZIN, SAKIT, TIDAK_HADIR (buat saja) |
| PATCH | `/attendances/{id}` | AA, D | Koreksi; `status`, `reason` wajib |
| GET | `/attendances/{id}/corrections` | AA, D, SA | |
| GET | `/me/attendances` | M | |

`PUT` pada record yang sudah ada mengembalikan 409 `DUPLICATE_ATTENDANCE`; perubahan hanya lewat `PATCH`.

### Laporan, dashboard, administrasi
| Method | Path | Peran | Prioritas |
|---|---|---|:-:|
| GET | `/reports/attendance` (filter kelas, mahasiswa, tanggal) | SA, AA, D, M | M |
| GET | `/reports/attendance/export?format=pdf\|xlsx` | sama | S |
| GET | `/dashboard/summary` | SA, AA, D | S |
| GET/PATCH | `/settings` | SA | M |
| GET | `/audit-logs` | SA | M |
| GET | `/health` | publik | M |

### Demo (hanya `APP_ENV=demo`)
| Method | Path | Keterangan |
|---|---|---|
| POST | `/demo/face/samples` | Daftarkan foto referensi DEMO-001 |
| POST | `/demo/recognize` | Unggah foto uji; simpan presensi simulasi bila cocok |
| GET | `/demo/attendances` | Berlabel simulasi |
| PUT | `/demo/clock` | Atur jam simulasi |
| DELETE | `/demo/data` | Reset data demo |

Semua endpoint demo memerlukan peran `demo_tester`. Ketentuan instance demo:
- Seed membuat DEMO-001, satu kelas, dan satu sesi mulai 08:00:00.
- `/demo/face/samples` menerima `image` dan `source_note` (sumber dan izin foto, wajib). Satu sampel `front` cukup untuk mengaktifkan registrasi demo.
- Rute kiosk, presensi manual, dan tutup sesi tidak didaftarkan; tidak ada pengisian otomatis TIDAK_HADIR. Di environment lain router tidak didaftarkan sehingga menghasilkan 404 (AC-13).

## 3. Contoh: frame kiosk
`POST /api/v1/kiosk/frames` (multipart `image`). Sesi diambil dari token, bukan dari input.

```json
{"matched": true, "student": {"nim": "…", "full_name": "…"}, "status": "HADIR",
 "recorded_at": "…", "liveness": "not_checked"}
```
```json
{"matched": false, "code": "UNKNOWN_FACE", "message": "Wajah tidak dikenali"}
```
Bila FR-22 dikerjakan, ditambahkan `POST /kiosk/liveness-challenges` (K) dan frame menyertakan `challenge_id`.

Respons kiosk tidak memuat similarity. Respons demo memuat `similarity`, `threshold`, `decision`, `simulation: true`, dan `liveness: "not_applicable"`.

## 4. Kode Kesalahan
| Kode | HTTP |
|---|:-:|
| `VALIDATION_ERROR` | 422 |
| `INVALID_CREDENTIALS`, `TOKEN_EXPIRED` | 401 |
| `FORBIDDEN` | 403 |
| `NOT_FOUND` | 404 |
| `IN_USE`, `DUPLICATE_ATTENDANCE`, `SESSION_EXPIRED`, `CONSENT_REQUIRED`, `FACE_ALREADY_REGISTERED` | 409 |
| `FILE_TOO_LARGE` / `UNSUPPORTED_MEDIA` | 413 / 415 |
| `NO_FACE`, `MULTIPLE_FACES`, `POOR_QUALITY`, `LIVENESS_FAILED`, `INCONSISTENT_SAMPLES` | 422 |
| `RATE_LIMITED` | 429 |
| `MODEL_UNAVAILABLE`, `DB_ERROR` | 503 |

`UNKNOWN_FACE` memakai HTTP 200 dengan `matched=false`. `CAMERA_UNAVAILABLE` ditangani di browser.
