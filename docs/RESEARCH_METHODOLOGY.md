# FacePress — Research Methodology

Versi 0.1 · Acuan: PROJECT_REQUIREMENTS.md (NFR), COMPUTER_VISION_DESIGN.md

Tujuan: menjelaskan cara mengevaluasi sistem. **Belum ada pengumpulan data atau hasil pengujian.**

## 1. Pertanyaan Penelitian (usulan, perlu persetujuan pembimbing)
- RQ1: Seberapa akurat pipeline deteksi dan pengenalan wajah (implementasi aktual F1: SCRFD-500M_KPS + MobileFaceNet@WebFace600K; judul awal: YOLOv8 + ArcFace) pada verifikasi dan identifikasi untuk skala satu kelas?
- RQ2: Bagaimana pengaruh pencahayaan, jarak, pose, dan oklusi?
- RQ3: Berapa latensi pada GPU RTX 2050 dan CPU laptop target?
- RQ4: Seberapa rentan sistem terhadap serangan foto dan video (dan, bila dikerjakan, apa pengaruh liveness)?

Jenis penelitian: rekayasa prototype dengan evaluasi eksperimental.

## 2. Alur
```mermaid
flowchart LR
  A[Persetujuan dan etik] --> B[Pengumpulan data] --> C[Pembagian per subjek]
  C --> D[Kalibrasi T dan M] --> E[Bekukan konfigurasi] --> F[Uji pada data tes] --> G[Analisis dan laporan]
```

## 3. Data
**Syarat sebelum mengumpulkan:** persetujuan tertulis tujuan `research`, persetujuan pembimbing/institusi, penilaian dampak pelindungan data, relawan ≥ 18 tahun.

- Peserta: target usulan 30–50 orang, termasuk kelompok yang **tidak didaftarkan** (uji orang tak dikenal).
- Per orang: sampel registrasi (5 pose) dan gambar uji pada sesi/hari berbeda.
- Kondisi: jarak 0,4 / 1,0 / 1,5 m; terang / redup / cahaya belakang; frontal / menoleh; dengan / tanpa kacamata dan masker.
- Penyimpanan: `research/datasets/`, tidak di-commit, terenkripsi, ID anonim, tanggal pemusnahan tercatat. Terpisah dari database aplikasi.
- Foto tokoh publik (identitas demo) **tidak** dipakai sebagai data evaluasi.

**Pembagian:** subjek kalibrasi dan subjek tes tidak beririsan. Threshold tidak boleh disetel pada data tes.

## 4. Metrik Pengenalan
### Verifikasi (1:1)
- Pasangan *genuine* (orang sama) dan *impostor* (orang berbeda).
- **FAR(T)** = impostor diterima ÷ total impostor.
- **FRR(T)** = genuine ditolak ÷ total genuine.
- **TAR(T)** = genuine diterima ÷ total genuine = 1 − FRR(T).
- **ROC:** TAR terhadap FAR untuk semua T (sumbu FAR logaritmik); laporkan AUC, EER, dan TAR@FAR=0,1%.

### Identifikasi open-set (1:N, sesuai kiosk)
- **FPIR** = probe tak terdaftar yang diterima sebagai siapa pun ÷ total probe tak terdaftar.
- **FNIR** = probe terdaftar yang ditolak atau salah dikenali ÷ total probe terdaftar. Salah identitas dilaporkan terpisah.
- Aturan keputusan penuh (T dan M) dan ukuran galeri N dicatat. Galeri lebih besar dari jumlah relawan tidak boleh diklaim teruji.

### Kalibrasi
Pada data kalibrasi, pilih T dan M dengan FRR terkecil yang masih memenuhi target FAR/FPIR. Bekukan, lalu ukur sekali pada data tes.

### Kecukupan sampel
Jika 0 kesalahan teramati pada n percobaan independen, batas atas 95% ≈ 3/n. Mendukung klaim FAR ≤ 0,1% memerlukan sekurangnya sekitar 3.000 percobaan impostor, dan FRR ≤ 5% sekitar 60 percobaan genuine. Pasangan dari sedikit orang **tidak independen**, sehingga laporkan jumlah subjek, jumlah pasangan, dan interval kepercayaan dengan bootstrap per subjek. Klaim dibatasi sesuai kekuatan data.

## 5. Metrik Deteksi (mAP)
mAP hanya mengukur **detector**, bukan recognizer wajah.
- Data: set uji sendiri yang dianotasi kotak wajah; opsional subset WIDER FACE validation setelah ketentuan lisensinya diperiksa.
- TP bila IoU ≥ ambang. Laporkan mAP@0,5 dan mAP@0,5:0,95, precision, recall. Dengan satu kelas, mAP = AP kelas wajah.
- Kesalahan landmark (NME) dilaporkan bila anotasi landmark tersedia.

## 6. Waktu Inferensi
- Per tahap (praproses, deteksi, kualitas, alignment, embedding, pencocokan) dan total di server; end-to-end di browser.
- Buang ≥ 10 permintaan pemanasan, ukur ≥ 200; laporkan rata-rata, p50, p95, p99.
- GPU dan CPU terpisah; catat perangkat, driver, versi library, hash model, mode daya (terhubung listrik).
- Catat RSS dan VRAM puncak.

## 7. Uji Spoofing
Serangan: foto cetak, foto di layar ponsel, video di layar. Catat jumlah percobaan per jenis.
- **APCER** = serangan diterima sebagai asli ÷ total serangan.
- **BPCER** = orang asli ditolak liveness ÷ total percobaan asli.

Tanpa liveness, serangan diperkirakan sebagian besar lolos; hasilnya tetap dilaporkan sebagai *baseline*. Pengujian ini tidak setara sertifikasi ISO/IEC 30107-3.

## 8. Reproduksibilitas dan Pelaporan
Simpan konfigurasi, seed, versi, hash model, dan skrip per eksperimen di `research/experiments/`. Laporan memuat jumlah data, kegagalan akuisisi (NO_FACE, POOR_QUALITY), hasil per kondisi, dan target yang tidak tercapai. Jangan menyalin angka publikasi model sebagai hasil FacePress.
