# FacePress — Database Design

Versi 0.1 · PostgreSQL 16+ · Acuan: SRS.md, SYSTEM_ARCHITECTURE.md

Tujuan: menetapkan skema, batasan integritas, dan aturan data. Migrasi dibuat dengan Alembic pada tahap implementasi.

## 1. Konvensi
- Primary key `uuid DEFAULT gen_random_uuid()`; waktu `timestamptz` (UTC).
- Nama tabel jamak, `snake_case`. Semua tabel memiliki `created_at`; tabel yang dapat diubah memiliki `updated_at`.
- Nilai terbatas memakai `text` + `CHECK` agar migrasi mudah.
- Produksi (`facepress`) dan demo (`facepress_demo`) memakai skema yang sama, user database berbeda, dan `CONNECT` silang dicabut.

## 2. ERD
```mermaid
erDiagram
  users ||--o| students : "akun"
  users ||--o| lecturers : "akun"
  users ||--o{ refresh_tokens : memiliki
  faculties ||--o{ study_programs : memiliki
  study_programs ||--o{ students : memiliki
  study_programs ||--o{ courses : memiliki
  academic_years ||--o{ semesters : memiliki
  courses ||--o{ classes : dibuka
  semesters ||--o{ classes : pada
  lecturers ||--o{ classes : mengajar
  classes ||--o{ enrollments : memiliki
  students ||--o{ enrollments : ikut
  classes ||--o{ schedules : memiliki
  classes ||--o{ attendance_sessions : memiliki
  attendance_sessions ||--o{ attendances : mencatat
  students ||--o{ attendances : memiliki
  attendances ||--o{ attendance_corrections : riwayat
  students ||--o{ consents : memberi
  students ||--o{ face_enrollments : memiliki
  face_enrollments ||--o{ face_samples : berisi
  students ||--o{ deletion_requests : mengajukan
```

## 3. Tabel
`PK id` dan kolom waktu standar tidak diulang.

### Identitas dan akses
| Tabel | Kolom utama | Batasan |
|---|---|---|
| `users` | username, password_hash, role, is_active, must_change_password, last_login_at | `UNIQUE(lower(username))`; role ∈ super_admin, academic_admin, lecturer, student (+ demo_tester di demo) |
| `refresh_tokens` | user_id, token_hash, family_id, expires_at, revoked_at | token disimpan sebagai hash |
| `students` | user_id (nullable), nim, full_name, study_program_id, status | `UNIQUE(nim)`; status ∈ active, graduated, withdrawn |
| `lecturers` | user_id, employee_no, full_name | `UNIQUE(employee_no)` |

### Akademik
| Tabel | Kolom utama | Batasan |
|---|---|---|
| `faculties` | code, name | `UNIQUE(code)` |
| `study_programs` | faculty_id, code, name | `UNIQUE(code)` |
| `academic_years` | name, starts_on, ends_on | `CHECK(ends_on > starts_on)` |
| `semesters` | academic_year_id, term, is_active | `UNIQUE(academic_year_id, term)` |
| `courses` | study_program_id, code, name, credits | `UNIQUE(code)` |
| `classes` | course_id, semester_id, lecturer_id, name | `UNIQUE(course_id, semester_id, name)` |
| `enrollments` | class_id, student_id | `UNIQUE(class_id, student_id)` |
| `schedules` | class_id, weekday, start_time, end_time, room | `CHECK(end_time > start_time)`, `CHECK(weekday BETWEEN 1 AND 7)` |

### Presensi
| Tabel | Kolom utama | Batasan |
|---|---|---|
| `attendance_sessions` | class_id, schedule_id (nullable), starts_at, ends_at, late_tolerance_min, status, opened_by, closed_at | status ∈ TERJADWAL, AKTIF, DITUTUP, DIBATALKAN; `CHECK(ends_at > starts_at)` |
| `attendances` | session_id, student_id, status, source, recorded_at, similarity, threshold, model_id, liveness_result, recorded_by | `UNIQUE(session_id, student_id)`; status ∈ HADIR, TERLAMBAT, IZIN, SAKIT, TIDAK_HADIR |
| `attendance_corrections` | attendance_id, old_status, new_status, reason, corrected_by | `reason` tidak kosong; append-only |

`source` ∈ `live_camera`, `manual`, `system` di produksi dan development. Di database demo setiap record wajib `upload_simulation`, sehingga instance demo tidak menjalankan penutupan sesi otomatis. Registrasi demo boleh aktif dengan satu sampel `front`; `source_note` foto disimpan di `audit_logs`.

### Biometrik
| Tabel | Kolom utama | Batasan |
|---|---|---|
| `consents` | student_id, purpose, text_version, granted_at, withdrawn_at, document_ref | purpose ∈ attendance, research; satu consent aktif per (student, purpose) |
| `face_enrollments` | student_id, status, model_id, created_by, activated_at | status ∈ draft, active; maksimum satu `active` per mahasiswa |
| `face_samples` | enrollment_id, pose, ciphertext, nonce, key_version, quality | pose ∈ front, left, right, up, down; `UNIQUE(enrollment_id, pose)`; `ON DELETE CASCADE` |
| `models` | role, name, version, file_sha256, license, source_url | `UNIQUE(file_sha256)`; `model_id` merujuk ke sini |
| `deletion_requests` | student_id, status, requested_at, processed_by, processed_at | status ∈ pending, done, rejected |

`ciphertext` berisi 512 float32 terenkripsi AES-256-GCM (termasuk tag). `nonce` 12 byte acak per baris. Tidak ada kolom foto.

### Operasional
| Tabel | Kolom utama |
|---|---|
| `audit_logs` | actor_user_id, action, entity_type, entity_id, detail (jsonb tanpa data biometrik), ip, occurred_at |
| `settings` | key, value (jsonb), updated_by |

## 4. Batasan dan Indeks Penting
```sql
CREATE UNIQUE INDEX uq_active_enrollment ON face_enrollments (student_id)
  WHERE status = 'active';
CREATE UNIQUE INDEX uq_active_consent ON consents (student_id, purpose)
  WHERE withdrawn_at IS NULL;
CREATE UNIQUE INDEX uq_active_session ON attendance_sessions (class_id)
  WHERE status = 'AKTIF';

-- Migrasi memilih satu sesuai APP_ENV
ALTER TABLE attendances ADD CONSTRAINT ck_source_env
  CHECK (source IN ('live_camera','manual','system'));   -- production, development
-- CHECK (source = 'upload_simulation');                 -- demo

CREATE INDEX ix_att_student ON attendances (student_id, recorded_at DESC);
CREATE INDEX ix_session_class ON attendance_sessions (class_id, starts_at DESC);
CREATE INDEX ix_audit_time ON audit_logs (occurred_at DESC);
```

## 5. Aturan Transaksi
- **Simpan presensi:** kunci baris sesi (`SELECT ... FOR SHARE`), periksa status dan waktu, lalu `INSERT`. Pelanggaran unik menjadi `DUPLICATE_ATTENDANCE`.
- **Tutup sesi:** ubah status dan sisipkan TIDAK_HADIR untuk peserta tanpa record dalam satu transaksi (`ON CONFLICT DO NOTHING`).
- **Aktifkan registrasi:** hapus enrollment aktif lama dan aktifkan yang baru dalam satu transaksi.
- **Cabut persetujuan:** tandai consent, hapus enrollment (cascade), tulis audit dalam satu transaksi; lalu kosongkan cache embedding.

## 6. Retensi
| Data | Retensi | Catatan |
|---|---|---|
| Embedding | Sampai lulus, keluar, atau persetujuan dicabut | Status mahasiswa nonaktif memicu penghapusan |
| Draft registrasi | 24 jam | Dibersihkan otomatis |
| Presensi dan audit | Mengikuti kebijakan institusi (**belum ditetapkan**) | |
| Backup | Usulan 30 hari | Embedding terhapus masih ada di backup sampai kedaluwarsa; jelaskan pada formulir persetujuan |
