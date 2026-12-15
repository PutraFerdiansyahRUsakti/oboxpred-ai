# Laporan Bukti Eksekusi Pengujian & Evaluasi — OBoxResto&Cafe (Tim A26-CS228)

Dokumen ini berisi **output aktual hasil eksekusi pengujian nyata** pada tanggal **15 Desember 2026** terhadap layanan produksi Vercel, validasi backend Node.js, layanan FastAPI (`prediction-obox/api/index.py`), parity bobot JSON vs `scikit-learn`, dan dataset analisis Data Science. Seluruh kode kasus uji (`FS-U01` s.d. `DS-Q05`) berkorespondensi 1-ke-1 dengan workbook `[Asah 2026] Log Pengujian dan Evaluasi - A26-CS228.xlsx` (50 kasus uji).

---

## 1. Pengujian Build, Produksi Live & Keamanan API (Full-Stack — `FS-U01` s.d. `FS-U06`)

```text
# FS-U01: Build Frontend Produksi & Cek Sintaks Backend
> npm --prefix orangebox-kds/frontend run build
✓ 73 modules transformed.
dist/index.html                   0.82 kB | gzip:  0.46 kB
dist/assets/index-D4mp1qz4.css   15.45 kB | gzip:  3.83 kB
dist/assets/index-50BnRzLu.js   301.74 kB | gzip: 90.18 kB
✓ built in 851ms (exit code 0)

> npm --prefix orangebox-kds/backend run build
node --check seluruh 10 modul backend -> exit code 0

# FS-U02..U06: Verifikasi Live HTTPS, CORS & RBAC Produksi (15 Des 2026)
GET     https://obox-2nf9.vercel.app            -> HTTP 200 OK (SPA shell 821 bytes)
GET     https://obox-nine.vercel.app/health     -> HTTP 200 OK {"status":"ok","database":"connected","timestamp":"2026-12-15T01:57:28.870Z"}
OPTIONS https://obox-nine.vercel.app/api/orders -> HTTP 204 OK (Access-Control-Allow-Origin: https://obox-2nf9.vercel.app)
GET     https://obox-nine.vercel.app/api/orders (tanpa JWT)        -> HTTP 401 Unauthorized
POST    https://obox-nine.vercel.app/api/auth/login (password salah) -> HTTP 401 Unauthorized
```

## 2. Pengujian Validasi Input Pesanan & Transisi Status KDS (`FS-U07` s.d. `FS-U14`)

Dieksekusi langsung terhadap `validateCreateOrder` (`backend/src/routes/orders.js`) dan aturan `NEXT_STATUS` (`backend/src/routes/tickets.js`):

```text
FS-U07 Valid order Meja 5 (2 item)            => VALID (lolos)
FS-U08 Negatif: tanpa nomor meja              => DITOLAK (400): Nomor meja wajib diisi.
FS-U09 Negatif: tanpa item (array kosong)     => DITOLAK (400): Pesanan harus berisi minimal 1 item menu.
FS-U10 Negatif: quantity = 0                  => DITOLAK (400): Jumlah (quantity) pada item ke-1 harus lebih dari 0.
FS-U11 Negatif: quantity negatif (-2)         => DITOLAK (400): Jumlah (quantity) pada item ke-1 harus lebih dari 0.
FS-U12 Negatif: menu_item_id = "abc"          => DITOLAK (400): menu_item_id pada item ke-1 tidak valid.
FS-U13 Valid: tambah item ke Open Tab (#12)   => VALID (lolos)
FS-U14 Aturan NEXT_STATUS (tickets.js)        => { Pending: "Cooking", Cooking: "Ready to Serve" }
```

### Riwayat Temuan Bug, Perbaikan & Uji Ulang (Commit Git Nyata)

| Commit | Temuan / Kendala Saat Pengujian | Perbaikan & Hasil Uji Ulang |
| :--- | :--- | :--- |
| [`9d48666`](https://github.com/PutraFerdiansyahRUsakti/OBOX/commit/9d48666) (OBOX) | Race condition saat polling antrean & label UI belum konsisten | Pembatasan query polling & perbaikan race condition; uji ulang lulus |
| [`7a7120f`](https://github.com/PutraFerdiansyahRUsakti/OBOX/commit/7a7120f) (OBOX) | Input label `Takeaway` sempat memicu error tampilan pada Order/KDS/Dashboard | Perbaikan `formatTableLabel` di 4 komponen; uji ulang lulus |
| [`31e1f87`](https://github.com/PutraFerdiansyahRUsakti/OBOX/commit/31e1f87) (OBOX) | Pada akun Manager, notifikasi suara dari stasiun Bar berbunyi ulang tiap pindah tab | Penyempurnaan filter state notifikasi di `App.jsx` & `StationBoard.jsx`; uji ulang lulus |
| [`e9f133d`](https://github.com/PutraFerdiansyahRUsakti/OBOX/commit/e9f133d) (OBOX) | Console menampilkan error percobaan WebSocket pada Vercel Serverless | Deteksi mode serverless & otomatis beralih ke polling 3 detik; console bersih |
| [`e2842c8`](https://github.com/PutraFerdiansyahRUsakti/oboxpred-ai/commit/e2842c8) & [`ba9c558`](https://github.com/PutraFerdiansyahRUsakti/oboxpred-ai/commit/ba9c558) (oboxpred-ai) | Ukuran scikit-learn melebihi limit Vercel 250 MB & path FastAPI perlu preservasi | Ekspor bobot JSON (~3,5 KB, deploy <15 MB) & fix `vercel.json`; 4 endpoint HTTP 200 OK |

---

## 3. Pengujian Endpoint FastAPI, Parity Model & Validasi `/predict-prep-time` (`AI-U01` s.d. `AI-P08`)

- **`GET /health`:** HTTP `200` → `{"status": "healthy", "model_used": "Ridge", "total_menus": 142, "gemini_configured": false}`
- **`GET /menus`:** HTTP `200` → `142` menu resmi termuat; `?search=Nasi%20Goreng` menemukan `4` varian.
- **Parity Bobot JSON vs `scikit-learn` (`.joblib`) pada 4 sampel acak (`index 0, 500, 1200, 1999`):** maksimum selisih absolut = **`1.07e-14`** (identik secara matematis).

| Kode | Kasus Uji (`POST /predict-prep-time`) | HTTP | Output Aktual |
| :--- | :--- | :---: | :--- |
| `AI-P01` | Prediksi valid jam sibuk (Panggangan + Minuman, antrean 4) | `200` | `est=32.3 mnt (30–34 mnt), matched=2, unknown=[]` |
| `AI-P02` | Prediksi valid non-peak (Minuman ringan, antrean 0) | `200` | `est=1.1 mnt (1–3 mnt), matched=1, unknown=[]` |
| `AI-P03` | Prediksi antrean padat (Kompor + Fryer, antrean 10) | `200` | `est=59.3 mnt (57–61 mnt), matched=2, unknown=[]` |
| `AI-P04` | Prediksi campuran menu dikenal + tidak dikenal | `200` | `est=12.7 mnt (11–15 mnt), matched=1, unknown=['Sushi Salmon Fiktif']` |
| `AI-P05` | Input negatif: semua menu tidak dikenal | `400` | `{'message': 'Tidak ada menu valid yang ditemukan dalam pesanan.', 'unknown_items': ['Menu Tidak Ada XYZ']}` |
| `AI-P06` | Input negatif: daftar items kosong | `422` | `[{'type': 'too_short', 'loc': ['body', 'items'], 'msg': 'List should have at least 1 item after validation, not 0', 'inp` |
| `AI-P07` | Input negatif: qty = 0 | `422` | `[{'type': 'greater_than_equal', 'loc': ['body', 'items', 0, 'qty'], 'msg': 'Input should be greater than or equal to 1',` |
| `AI-P08` | Input negatif: order_hour di luar 0-23 (jam 25) | `422` | `[{'type': 'less_than_equal', 'loc': ['body', 'order_hour'], 'msg': 'Input should be less than or equal to 23', 'input': ` |

---

## 4. Pengujian 12 Kalimat Ekstraksi Teks Bebas & Fallback (`POST /parse-order` — `AI-G01` s.d. `AI-G12`)

Dijalankan tanpa `GEMINI_API_KEY` (simulasi kegagalan / batas kuota API sesuai Rencana Uji Project Plan Bagian F — minimal 10 kalimat meliputi normal, singkatan, typo, menu tidak dikenal, kalimat di luar konteks, dan input kosong):

| Kode | Kategori Kalimat | Input Teks | HTTP | Meja | Item Terekstrak | `unmatched_text` |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| `AI-G01` | Kalimat normal + nomor meja | `Meja 5 pesan 2 nasi goreng telur sama 2 es teh manis` | `200` | 5 | 2x Nasi Goreng Telur, 2x Teh Manis/Tawar | - |
| `AI-G02` | Singkatan kasir (nasgor, es teh) | `meja 3 1 nasgor spesial, 2 es teh` | `200` | 3 | 1x Nasi Goreng Spesial, 2x Teh Manis/Tawar | - |
| `AI-G03` | Salah ketik / typo ringan | `meja 7 pesan 1 nasi aym bakar dan 1 kopi susu` | `200` | 7 | 1x Nasi Ayam Bakar | 1 kopi susu |
| `AI-G04` | Takeaway tanpa nomor meja | `bungkus 2 kentang goreng sama 1 lemon tea` | `200` | - | 1x Lemon Tea | bungkus 2 kentang goreng |
| `AI-G05` | Banyak item campuran makanan & minuman | `meja 12 pesan 1 ayam geprek, 1 mie goreng, 2 jus alpukat` | `200` | 12 | 1x Nasi Ayam Geprek, 1x Mie Jawa Goreng | 2 jus alpukat |
| `AI-G06` | Menu paket / variasi menu | `meja 2 pesan 1 paket obox 1 sama 1 roti bakar coklat` | `200` | 2 | 1x Roti Bakar Coklat | 1 paket obox 1 |
| `AI-G07` | Dengan catatan / teks tambahan | `meja 4 nasi goreng 1 tidak pedas, teh tawar 1` | `200` | 4 | - | nasi goreng 1 tidak pedas, teh tawar 1 |
| `AI-G08` | Menu tidak ada di katalog (unknown) | `meja 8 pesan 2 sushi salmon sama 1 ramen jepang` | `200` | 8 | - | 2 sushi salmon, 1 ramen jepang |
| `AI-G09` | Campuran menu valid + menu tidak ada | `meja 6 pesan 1 nasi ayam bakar sama 1 pizza pepperoni` | `200` | 6 | 1x Nasi Ayam Bakar | 1 pizza pepperoni |
| `AI-G10` | Kalimat di luar konteks #1 (tanya cuaca) | `hari ini cuacanya panas banget ya` | `200` | - | - | hari ini cuacanya panas banget ya |
| `AI-G11` | Kalimat di luar konteks #2 (obrolan umum) | `halo selamat malam, apakah restoran buka sampai jam 10?` | `200` | - | - | halo selamat malam, apakah restoran buka sampai jam 10? |
| `AI-G12` | Input negatif: teks kosong | `` | `422` | - | (ditolak validasi) | - |

> **Hasil Uji Keamanan & Fallback:** Pada 2 kalimat di luar konteks (`AI-G10`, `AI-G11`) dan menu tidak ada di katalog (`AI-G08`), sistem menghasilkan **0 halusinasi menu** (`items = []`) dan menandai frasa yang belum cocok ke `unmatched_text` untuk dikonfirmasi manual oleh waiter.

---

## 5. Verifikasi Kualitas Data & Anti-Leakage Data Science (`DS-Q01` s.d. `DS-Q05`)

- **`DS-Q01` Katalog Menu Primer (`menu_clean.csv`):** `142` baris menu resmi, `0` missing values pada kolom inti (`kategori`, `nama_menu`, `waktu_persiapan`, `stasiun`, `kompleksitas`).
- **`DS-Q02` Pemeriksaan Duplikasi:** `0` duplikat `menu_id`; ditemukan `1` nama sama (`Chocolate`) yang valid karena berbeda kategori dan stasiun (`menu.41` *Ice Blend/Blender* Rp 15.000 vs `menu.56` *Lainnya/Bar* Rp 14.000/15.000).
- **`DS-Q03` Missing Values Pesanan (`synthetic_orders.csv`):** `2000` baris transaksi simulasi dengan **`0` missing values**.
- **`DS-Q04` Anti-Leakage Train/Test & Outlier IQR:** rentang mentah `1.0–110.7` menit; filter `1,5×IQR` (`1,0–42,75` menit) menghapus `109` outlier **hanya pada train set** (`1.600 -> 1491` baris), sementara `400` baris test set dibiarkan utuh tanpa kebocoran data.
- **`DS-Q05` Konsistensi Statistik:** rata-rata hitung ulang CSV = **`19.08` menit**, identik dengan `ds_insights_summary.json` (**`19.08` menit**).
