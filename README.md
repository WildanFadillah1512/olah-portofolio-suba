# 🏗️ Olah Porto — Architecture Portfolio Manager

Toolset Python untuk memproses dan mengorganisir portofolio arsitektur **Suba Arch**. Terdiri dari dua script utama: konversi gambar ke WebP + watermark, dan organisasi file portofolio ke folder client secara otomatis.

---

## 📦 Struktur Proyek

```
olah-porto/
├── process_images.py       # Konversi gambar → WebP + watermark
├── organize_portfolio.py   # Distribusi metadata & rename file client
└── README.md
```

---

## 🖼️ 1. `process_images.py` — Image Processor

Mengonversi gambar arsitektur (PNG, JPG, JPEG, BMP, TIFF) menjadi **WebP teroptimasi** (≤200KB) dengan watermark logo.

### Fitur

| Fitur | Deskripsi |
|---|---|
| **Konversi WebP** | Konversi otomatis ke format `.webp` dari berbagai format gambar |
| **Optimasi Ukuran** | Binary search quality untuk menjaga file ≤200KB |
| **Watermark** | Penambahan logo otomatis (20% lebar gambar, posisi kiri-tengah) |
| **Skip Existing** | File yang sudah diproses akan di-skip |
| **Batch Processing** | Proses seluruh folder dan subfolder sekaligus |

### Penggunaan

```bash
# Default: proses folder HUNIAN
python process_images.py

# Custom source, destination, dan logo
python process_images.py --src "KOMERSIAL" --dst "Hasil\KOMERSIAL" --logo "contoh\logo-suba.png"
```

### Argumen

| Argumen | Default | Deskripsi |
|---|---|---|
| `--src` | `HUNIAN` | Direktori sumber gambar |
| `--dst` | `Hasil\HUNIAN` | Direktori output |
| `--logo` | `contoh\logo-suba.png` | Path file logo untuk watermark |

---

## 📂 2. `organize_portfolio.py` — Portfolio Organizer

Mengorganisir portofolio: mendistribusikan file metadata `.txt` ke folder client yang sesuai dan me-rename file `.webp` dengan format penamaan standar.

### Fitur

| Fitur | Deskripsi |
|---|---|
| **Distribusi TXT** | Matching otomatis file metadata ke folder client berdasarkan nama |
| **Smart Matching** | Exact match, contains, dan partial match dengan scoring |
| **Rename WebP** | Rename file webp ke format: `namaclient_subfolder_daerah_bulan_tahun.webp` |
| **Normalisasi Nama** | Menghapus prefix (Bp., Bpk, Ibu, Pak, dll.) untuk matching akurat |
| **Dry Run Mode** | Preview perubahan tanpa eksekusi |
| **Multi-Category** | Mendukung 7 kategori: Hunian, Komersial, Bangunan Publik, Interior Only, Perumahan, Uncategorize, Industri |

### Penggunaan

```bash
# Preview perubahan (dry run)
python organize_portfolio.py --dry-run

# Eksekusi perubahan
python organize_portfolio.py --execute
```

### Workflow

```
┌──────────────────────────────┐
│  1. Scan folder client       │  ← 7 kategori portofolio
│     di semua kategori        │
├──────────────────────────────┤
│  2. Scan file TXT            │  ← dari OUTPUT_EXTRACTED
│     di OUTPUT_EXTRACTED      │
├──────────────────────────────┤
│  3. Match & distribusi TXT   │  ← Smart matching (score-based)
│     ke folder client         │
├──────────────────────────────┤
│  4. Rename file WebP         │  ← Format standar penamaan
│     di folder client         │
└──────────────────────────────┘
```

### Format Metadata TXT

Script mem-parse file `.txt` dengan format:

```
Nama Client : John Doe
Daerah      : Jakarta
Tahun       : 2024
Bulan       : Maret
Gaya Desain : Modern
```

### Format Rename WebP

```
{NamaClient}_{Subfolder}_{Daerah}_{Bulan}_{Tahun}[_counter].webp
```

Contoh: `Adrian_ext_Depok_Januari_2021_1.webp`

---

## ⚙️ Prasyarat

- **Python 3.7+**
- **Pillow** (untuk `process_images.py`)

```bash
pip install Pillow
```

---

## 📁 Struktur Direktori Portofolio

Script ini dirancang untuk struktur folder berikut:

```
Suba Arch Categorized Portofolio/Hasil/
├── HUNIAN/
│   ├── Kontemporer/
│   │   └── {Client Folder}/
│   │       ├── ext/       ← Eksterior
│   │       ├── int/       ← Interior
│   │       └── *.webp
│   ├── Minimalis/
│   ├── Modern/
│   ├── Scandinavian/
│   └── ...
├── KOMERSIAL/
├── BANGUNAN PUBLIK/
├── INTERIOR ONLY/
├── PERUMAHAN/
├── INDUSTRI/
├── UNCATEGORIZE/
└── OUTPUT_EXTRACTED/     ← File TXT metadata client
```

---

## 📜 Lisensi

Internal tool — Suba Arch.
