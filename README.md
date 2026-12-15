# OrangeBox AI Service — Prediksi Waktu Penyiapan Pesanan & Ekstraksi Pesanan (Gen AI)

Layanan Machine Learning dan Generative AI berbasis **FastAPI** untuk sistem **OBoxResto&Cafe (OrangeBox Food Corner)** — Capstone Project Tim A26-CS228.

Repository ini menyediakan dua kapabilitas AI utama yang terintegrasi dengan backend aplikasi kasir & Kitchen Display System (KDS):
1. **Prediksi Waktu Penyiapan Pesanan (Machine Learning / Regresi):** Memperkirakan durasi penyiapan pesanan (dalam menit beserta rentang estimasi) berdasarkan komposisi menu, beban stasiun dapur, kompleksitas masak, jam pemesanan, dan antrean aktif.
2. **Ekstraksi Pesanan Teks Bebas (Generative AI / Google Gemini API):** Mengubah catatan teks bebas dari waiter/kasir (termasuk singkatan menu) menjadi format JSON terstruktur yang dicocokkan langsung dengan 142 menu resmi OrangeBox.

---

## 1. Permasalahan yang Diselesaikan

### A. Masalah Utama UMKM (Komunikasi & Koordinasi Pesanan)
**OrangeBox Food Corner** adalah usaha kuliner (Indonesian & Western food serta minuman) di Jakarta Selatan yang berdiri sejak 2018. Meskipun sudah memakai aplikasi POS dasar, **komunikasi dan penyampaian pesanan dari kasir/waiters ke dapur masih dilakukan secara lisan atau lewat nota fisik**.

Pada jam sibuk, pola komunikasi manual ini menimbulkan beberapa masalah operasional:
- **Urutan pesanan menjadi acak:** pesanan yang masuk belakangan kadang diproses lebih dulu.
- **Konfirmasi lisan berulang:** waiters harus bolak-balik bertanya ke dapur untuk memastikan pesanan sudah masuk, sedang dimasak, atau berapa lama lagi selesai.
- **Risiko kesalahan pesanan meningkat** dan **waktu tunggu pelanggan menjadi lama**, sehingga memicu keluhan pelanggan.

### B. Pengguna Sasaran
- **Pengguna utama:** **Waiters** dan **Kitchen Crew** OrangeBox Food Corner.
- **Pengguna pendukung / PIC:** **Kasir / Manager (Mirza Sani)**.

### C. Penanganan Sebelum Ada Solusi
- Koordinasi pesanan antara waiters dan dapur dilakukan secara **lisan** atau menggunakan **nota fisik**.
- **Estimasi waktu penyiapan pesanan** selama ini hanya mengandalkan **perkiraan subjektif staf (kira-kira)** tanpa acuan objektif terhadap panjang antrean dapur, kompleksitas menu, maupun beban masing-masing stasiun masak.

### D. Peran Model AI dalam Solusi
Sebagai bagian pendukung dari aplikasi web *Order & Kitchen Display System (KDS)* OrangeBox, layanan AI ini membantu memotong hambatan komunikasi antara waiters dan dapur melalui dua fitur:
1. **Model Estimasi Waktu Penyiapan Pesanan (Machine Learning / Regresi):** Menggantikan perkiraan lisan staf dengan estimasi durasi penyiapan yang terukur (menit + rentang estimasi) berdasarkan komposisi menu, beban stasiun (`Panggangan`, `Kompor`, `Fryer`, `Bar`, `Blender`, `Mesin Kopi`, `Beberapa`), kompleksitas, kebutuhan *pre-prep*, jam pesanan, dan antrean aktif (`current_queue`). Waiters dapat langsung memberi kepastian waktu tunggu ke pelanggan tanpa perlu mengganggu *kitchen crew* untuk konfirmasi lisan berulang.
2. **Ekstraksi Pesanan Teks Bebas (Generative AI — Google Gemini API):** Membantu waiters mengubah catatan teks bebas atau singkatan (contoh: *"meja 5 pesan 2 nasgor telor, 1 es teh"*) menjadi daftar pesanan terstruktur yang **dikonfirmasi ulang oleh waiter** sebelum dikirim ke layar dapur, sehingga mengurangi risiko salah catat dan miskomunikasi.

> **Catatan:** Fitur AI bersifat pendukung. Apabila layanan AI atau kuota Gemini API tidak tersedia, alur utama pencatatan pesanan manual dan pembaruan status dapur tetap berjalan normal.

---

## 2. Sumber Data, API, dan Library yang Digunakan

Seluruh data, layanan eksternal, dan pustaka yang digunakan dalam proyek ini:

### A. Dataset & Data Sumber
| Item | Lokasi | Sumber / Keterangan |
| :--- | :--- | :--- |
| Katalog Menu Resmi OrangeBox | `data/raw/MenuOboxFinal_Updated - Menu.csv` | Data primer UMKM OrangeBox Food Corner (142 baris varian menu dari daftar menu asli beserta kategori, tipe item, stasiun, metode masak, estimasi waktu persiapan dasar hasil wawancara/konfirmasi PIC, kompleksitas, dan status *pre-prep*). |
| Sampel Format Pesanan Mentah | `data/raw/pesanan-makanan.csv`, `data/raw/pesanan-minuman.csv` | Data contoh format pencatatan pesanan makanan & minuman OrangeBox sebagai acuan struktur data. |
| Katalog Menu Bersih | `data/processed/menu_clean.csv` | Hasil pembersihan dan standardisasi 142 menu oleh pipeline data (`src/data/data_generation.py`). |
| Dataset Pesanan Sintetis *(Berlabel Jelas)* | `data/processed/synthetic_orders.csv` | **Data simulasi/sintetis** (2.000 transaksi, `src/data/simulator.py`, `seed=42`) yang dibangkitkan dari profil operasional OrangeBox (jam buka 11:00–22:00, 15 meja, waktu persiapan PIC, antrean, dan beban stasiun) sebagai dataset latih & evaluasi model. |
| Dataset Pesanan Format Mentah | `data/processed/synthetic_orders_raw_format.csv` | Versi format mentah dari dataset pesanan sintetis untuk analisis tim Data Science. |
| Ringkasan & Visualisasi Analisis DS | `reports/ds_insights_summary.json`, `reports/figures/*.png`, `notebooks/ds_business_analysis.ipynb` | Hasil eksplorasi bisnis & analisis bottleneck stasiun oleh tim Data Science. |

### B. API Eksternal
- **Google Gemini API** (`https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`, default model `gemini-2.5-flash`) — digunakan pada endpoint `POST /parse-order` dengan *Structured JSON Output* (`responseSchema`). Dilengkapi *fallback rule-based parser* apabila API key tidak tersedia atau layanan mengalami gangguan.

### C. Library & Tools
- **Runtime & Package Manager:** Python `>= 3.12`, `uv`
- **REST API & Serving:** `FastAPI`, `Pydantic`, `Uvicorn` (`fastapi[standard]`), `httpx`
- **Data & Machine Learning:** `pandas`, `numpy`, `scikit-learn`, `joblib`
- **Eksplorasi & Notebook:** `marimo`, `ipykernel`
- **Deployment:** `Vercel` (Python Serverless via `api/index.py` & `vercel.json`) dan `Docker` (`Dockerfile`)

---

## 3. Kesesuaian dengan Data & Analisis Tim Data Science

Model prediksi dibangun berdasarkan karakteristik data dari tim Data Science (`reports/ds_insights_summary.json`):
- **Total data:** 142 menu resmi dan 2.000 transaksi pesanan (`rata-rata 19,08 menit`, `median 15,50 menit`).
- **Pola jam sibuk:** 58,0% pesanan terjadi pada jam sibuk (18:00–22:00) dengan rata-rata waktu persiapan 19,63 menit vs 18,32 menit di luar jam sibuk; jam tersibuk pada pukul 21:00 (250 pesanan, rata-rata 20,49 menit).
- **Bottleneck stasiun:** Stasiun **Panggangan** (rata-rata 30,06 menit), **Kompor** (29,82 menit), **Beberapa/Paket** (26,32 menit), dan **Fryer** (25,80 menit) jauh lebih lama dibandingkan **Bar** (15,64 menit), **Blender** (14,14 menit), dan **Mesin Kopi** (13,61 menit).
- **Dampak kompleksitas & pre-prep:** Pesanan dengan kompleksitas maksimum 3 membutuhkan rata-rata **27,98 menit** (vs **11,62 menit** untuk kompleksitas 1), dan pesanan yang membutuhkan *pre-prep* membutuhkan rata-rata **28,53 menit** (vs **17,51 menit** tanpa *pre-prep*).
- **Dampak antrean:** Antrean `> 10` pesanan menaikkan rata-rata waktu persiapan hingga **27,80 menit**.

---

## 4. Tahapan Preprocessing Data

Pipeline preprocessing diterapkan secara terstruktur di `src/model/preprocessing.py` dan `src/model/train.py` sebelum data masuk ke model ML:

1. **Pembersihan Target:** Menghapus baris dengan nilai target (`actual_prep_time`) kosong (`dropna`).
2. **Pemisahan Data (Train/Test Split):** Memisahkan 2.000 baris menjadi **80% data latih (1.600 baris)** dan **20% data uji (400 baris)** dengan `random_state=42`.
3. **Penanganan Outlier (IQR pada Data Latih):** Menerapkan filter **1,5 × IQR** khusus pada data latih (`filter_target_outliers_iqr`) agar tidak terjadi *data leakage* ke data uji:
   - Rentang valid: **1,0 – 42,75 menit**.
   - Jumlah data latih bersih: **1.491 baris** (109 outlier dihapus).
4. **Feature Engineering (31 Fitur):** Mengekstrak 31 fitur per pesanan dari komposisi menu dan kondisi dapur:
   - **29 Fitur Numerik:** `total_items`, `n_makanan`, `n_minuman`, `n_paket`, `sum_base_time`, `max_base_time`, `max_station_time`, `avg_complexity`, `max_complexity`, `high_complexity_count`, `unique_stations`, `preprep_count`, jumlah item per 7 stasiun (`n_stasiun_*`), jumlah item per 8 metode masak (`n_metode_*`), `order_hour`, dan `current_queue`.
   - **2 Fitur Biner:** `has_preprep` dan `is_peak_hour`.
5. **Transformasi Fitur (`ColumnTransformer`):**
   - Fitur numerik: `SimpleImputer(strategy="median")` diikuti `StandardScaler()`.
   - Fitur biner: `SimpleImputer(strategy="most_frequent")`.

---

## 5. Perbandingan Model & Alasan Pemilihan Model Terbaik

Seluruh model dilatih sendiri oleh tim dari dataset tim Data Science (tanpa AutoML, tanpa model siap pakai sebagai model utama, dan tanpa *fork* repository pihak lain). Evaluasi dilakukan terhadap **3 algoritma regresi** menggunakan pipeline preprocessing dan metrik evaluasi yang identik (**5-Fold Cross-Validation MAE**, **Test MAE**, **Test RMSE**, dan **Test R²**). Hasil lengkap tersimpan di `models/model_comparison.json`:

| Model | Konfigurasi Utama | 5-Fold CV MAE (menit) | Test MAE (menit) | Test RMSE (menit) | Test R² |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Ridge Regression (Terpilih)** | `alpha=1.0` | **1,622** | **1,607** | **2,030** | **0,9770** |
| Gradient Boosting | `n_estimators=200, lr=0.05, max_depth=4, subsample=0.8` | 1,726 | 2,489 | 5,016 | 0,8594 |
| Random Forest | `n_estimators=200, max_depth=12, min_samples_leaf=3` | 1,841 | 2,679 | 5,365 | 0,8391 |

![Perbandingan Model dan Fitur Dominan](reports/figures/04_model_comparison_and_features.png)

### Alasan Pemilihan Ridge Regression
1. **Performa Terbaik di Semua Metrik:** Ridge Regression menghasilkan error terendah pada data uji (**Test MAE 1,607 menit**, **Test RMSE 2,030 menit**) dengan **Test R² 0,9770**, jauh mengungguli Gradient Boosting (Test MAE 2,489 menit) dan Random Forest (Test MAE 2,679 menit).
2. **Sesuai dengan Struktur Masalah Dapur:** Waktu penyiapan pesanan bersifat dominan linear/aditif terhadap durasi stasiun terlama (`max_station_time`, koefisien `8,32`), panjang antrean (`current_queue`, koefisien `3,004`), jumlah item kompleksitas tinggi (`high_complexity_count`, koefisien `0,791`), dan *pre-prep* (`preprep_count`, koefisien `0,607`). Model berbasis pohon kesulitan melakukan ekstrapolasi pada kombinasi antrean/durasi yang lebih tinggi di data uji (terlihat dari lonjakan Test RMSE > 5 menit).
3. **Ringan & Cepat untuk Serving Online (Serverless):** Bobot hasil pelatihan diekspor ke `models/prep_time_model_weights.json` (~3,5 KB) sehingga inferensi di API (`src/server/inference.py`) berjalan dengan *pure Python* tanpa perlu memuat `scikit-learn`/`pandas` saat runtime di Vercel Serverless.

---

## 6. Fitur Tambahan Generative AI (`POST /parse-order`)

Fitur ini memanfaatkan **Google Gemini API** (`gemini-2.5-flash`) di `src/server/parse_order.py` untuk membantu kasir/waiter mengubah catatan teks bebas menjadi pesanan terstruktur:
- Menggunakan **System Instruction** yang memuat seluruh daftar 142 menu resmi OrangeBox agar model tidak mengarang menu di luar katalog.
- Menggunakan **Structured Output** (`responseMimeType: "application/json"` dengan `responseSchema` eksplisit dan `temperature: 0.1`) untuk mengekstrak `table_number`, daftar `items` (`nama_menu`, `qty`), serta `unmatched_text`.
- Setiap item hasil Gemini tetap divalidasi ulang terhadap katalog lokal (`resolve_menu`) untuk mendapatkan `menu_index` dan `menu_id` yang valid.
- Apabila `GEMINI_API_KEY` belum diatur atau terjadi kegagalan jaringan/kuota, sistem otomatis beralih ke parser cadangan berbasis aturan (`source: "fallback_rule"`) sehingga layanan tetap tersedia.

---

## 7. REST API (FastAPI) untuk Integrasi Full-Stack

Service REST API dibangun menggunakan **FastAPI** (`src/server/main.py`) dengan dukungan CORS dan dokumentasi interaktif otomatis di `/docs` (Swagger UI).

### Daftar Endpoint
| Method | Endpoint | Deskripsi |
| :--- | :--- | :--- |
| `GET` | `/` | Informasi status layanan dan tautan dokumentasi `/docs`. |
| `GET` | `/health` | Health check status model ML, jumlah menu termuat, dan status konfigurasi Gemini API. |
| `GET` | `/menus` | Daftar 142 menu resmi OrangeBox (mendukung query `?kategori=...` dan `?search=...`). |
| `POST` | `/predict-prep-time` | Memprediksi estimasi waktu penyiapan pesanan (menit & rentang min–max). |
| `POST` | `/parse-order` | Mengekstrak catatan teks bebas menjadi item pesanan terstruktur via Gemini API. |

### Contoh Request & Response

#### 1. `POST /predict-prep-time`
```json
// Request
{
  "items": [
    { "nama_menu": "Nasi Ayam Bakar", "qty": 2 },
    { "menu_id": "menu.78", "qty": 2 }
  ],
  "order_hour": 20,
  "current_queue": 4
}
```
```json
// Response (200 OK)
{
  "estimated_minutes": 34.2,
  "estimated_range": { "min": 32, "max": 36 },
  "total_items": 4,
  "matched_items": [
    { "menu_index": 34, "menu_id": "menu.34", "nama_menu": "Nasi Ayam Bakar", "qty": 2 },
    { "menu_index": 78, "menu_id": "menu.78", "nama_menu": "Teh Manis/Tawar (Ice)", "qty": 2 }
  ],
  "unknown_items": [],
  "model_used": "Ridge Regression"
}
```

#### 2. `POST /parse-order`
```json
// Request
{
  "text": "meja 5 pesan 2 nasgor telor sama 2 es teh manis"
}
```
```json
// Response (200 OK)
{
  "table_number": 5,
  "items": [
    { "menu_index": 44, "menu_id": "menu.44", "nama_menu": "Nasi Goreng Telur", "qty": 2 },
    { "menu_index": 75, "menu_id": "menu.75", "nama_menu": "Teh Manis/Tawar", "qty": 2 }
  ],
  "unmatched_text": [],
  "source": "gemini",
  "fallback_reason": null
}
```

---

## 8. Menjalankan Secara Lokal & Deployment

### Konfigurasi Environment
Salin `.env.example` menjadi `.env` dan isi API key Gemini Anda:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
CORS_ORIGINS=*
```

### Menjalankan Lokal (dengan `uv`)
```bash
# 1. Install dependensi
uv sync

# 2. (Opsional) Generate ulang dataset sintetis & latih ulang model
uv run generate
uv run train

# 3. Jalankan server FastAPI
uv run server
```
Akses dokumentasi interaktif di `http://localhost:8000/docs`.

### Deployment Online
- **Vercel Serverless:** Sudah dikonfigurasi melalui `api/index.py`, `vercel.json`, dan `requirements.txt`. Atur environment variable `GEMINI_API_KEY`, `GEMINI_MODEL`, dan `CORS_ORIGINS` di dashboard Vercel.
- **Docker:**
  ```bash
  docker build -t orangebox-ai-service .
  docker run -p 8000:8000 --env-file .env orangebox-ai-service
  ```
