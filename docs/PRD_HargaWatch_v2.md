# Product Requirements Document (PRD) v2.0
## HargaWatch Surabaya: Platform Analitik Disparitas Spasial Antar-Pasar dan Deteksi Dini Volatilitas Pangan Berbasis Data Terbuka SISKAPERBAPO

> **Versi Dokumen:** 2.0 (Empirical-Driven & Inclusive Baseline)  
> **Status:** Approved / Production-Ready Specification  
> **Target Rilis:** Semester 5 Capstone / Live Production Deployment  
> **Target Stack:** Next.js 15 (React 19) + Tailwind CSS v4 + Python 3.11/3.13 ML Pipeline + Supabase PostgreSQL  
> **Dokumen Terkait:** [ARCHITECTURE.md](./ARCHITECTURE.md), [laporan_eda_komprehensif.md](./laporan_eda_komprehensif.md)

---

## 1. Visi, Posisi Produk, dan Rekonsiliasi Masalah

### 1.1 Visi Produk
HargaWatch Surabaya dibangun sebagai **sistem pendukung keputusan (*Decision Support System - DSS*)** yang menganalisis disparitas harga spasial antar-pasar di Surabaya, memproyeksikan tren harga jangka pendek, dan mendeteksi anomali harga pangan secara kuantitatif, transparan, serta dapat dimanfaatkan oleh masyarakat umum, pelaku usaha, maupun pemangku kepentingan kebijakan.

### 1.2 Pembingkaian Masalah (*Problem Framing*) yang Realistis
Berdasarkan evaluasi kritis terhadap dinamika pasar riil di Surabaya:

1. **Rasionalitas Penghematan Belanja:**
   * Konsumen rumah tangga tidak rasional jika bepergian melintasi kota (biaya BBM motor Rp 8.000–10.000) hanya demi mengejar selisih Rp 2.500 saat membeli 250 gram cabai.
   * Nilai ekonomis informasi disparitas harga antar-pasar secara riil dirasakan oleh:
     * **Pelaku Usaha Kuliner / UMKM** (warung penyetan, katering, pedagang bakso): Belanja volume 10–30 kg komoditas/hari $\implies$ potensi efisiensi biaya hingga jutaan rupiah per bulan.
     * **Smart Shopping Basket (Keranjang Mingguan Keluarga):** Akumulasi belanja mingguan beragam bahan pokok (Beras + Minyak + Telur + Daging) senilai Rp 300.000–500.000, di mana akumulasi selisih harga total keranjang (Rp 35.000–50.000) mampu melampaui biaya transportasi.
2. **Karakteristik Data Rantai Pasok Hilir (*Downstream Data Reality*):**
   * Kota Surabaya adalah **konsumen netto (*net consumer*)** dengan ketergantungan pasokan pangan $>90\%$ dari luar daerah (Kediri, Blitar, Nganjuk, Lamongan).
   * Data bersumber dari **data hilir (harga konsumen di 6 pasar)**. Sistem berfungsi memantau **transmisi gejala pergerakan harga hilir**, bukan memprediksi gagal panen di tingkat hulu.
3. **Penyajian Informasi Objektif (Tanpa Birokratisasi Berlebihan):**
   * Platform menyajikan data apa adanya sebagai alat observabilitas, analisis data, dan rujukan publik, tanpa klaim fiktif seperti pengaturan anggaran APBD atau pengendalian armada logistik fisik.

### 1.3 Spesifikasi Detail Produk
Tabel berikut adalah spesifikasi produk sesuai brief dari dosen.

| Komponen | HargaWatch — Surabaya Food Price Intelligence & Early Warning |
| --- | --- |
| Nama Produk | HargaWatch |
| Judul Proyek | HargaWatch — Platform Intelijen Harga Pangan dan Early Warning Kota Surabaya |
| Wilayah | Kota Surabaya, dengan analisis harga pada berbagai pasar yang tersedia dalam sumber data |
| User Utama | Masyarakat/konsumen, Pemkot Surabaya, Dinas terkait, pengelola pasar, pedagang/UMKM, peneliti, dan stakeholder pangan |
| Tujuan Utama | Menyediakan harga pangan terkini, perbandingan harga antar pasar, tren harga, prediksi, dan peringatan dini perubahan harga agar masyarakat dapat mengambil keputusan belanja dan pemerintah memperoleh insight untuk pemantauan harga |
| Komoditas | Beras, gula, minyak goreng, telur, daging ayam, daging sapi, cabai, bawang merah, bawang putih, sayuran, dan komoditas strategis lain sesuai ketersediaan data |
| Sumber Data Utama | Data harga pangan pasar di Surabaya dari API/open data resmi yang tersedia, ditambah historical data untuk membangun analitik dan forecasting |
| Update Data | Otomatis melalui API dengan timestamp last updated. Sistem menyimpan data historis sehingga setiap pembaruan memperkaya time series |
| Data Pendukung | Cuaca, curah hujan, hari libur, Ramadan/Idulfitri/Natal-Tahun Baru, kalender, inflasi pangan, produksi/pasokan apabila tersedia, serta variabel lain yang secara metodologis relevan |
| Data Pipeline | API → validation → cleaning → standardisasi komoditas/pasar → database → analytics → dashboard/app. Sistem memberikan indikator jika API gagal atau data belum diperbarui |
| Best Price Finder | User memilih komoditas → sistem menampilkan harga dan pasar yang tersedia serta urutan harga berdasarkan data terbaru |
| Smart Shopping Basket | User membuat keranjang, misalnya beras + telur + cabai + bawang → sistem menghitung estimasi total biaya keranjang pada masing-masing pasar |
| Price Trend | Grafik perubahan harga harian/mingguan/bulanan per komoditas dan pasar |
| Price Change Analytics | Persentase kenaikan/penurunan harga, moving average, volatilitas, perubahan WoW/MoM, dan pola musiman |
| Price Volatility | Mengidentifikasi komoditas yang harganya relatif stabil dan yang memiliki fluktuasi tinggi |
| Spatial/Market Analytics | Peta pasar Kota Surabaya dengan harga komoditas, perubahan harga, dan indikator kondisi harga masing-masing pasar |
| Forecasting | Prediksi harga jangka pendek, misalnya 7–14 hari, menggunakan time-series/ML yang sesuai dan dibandingkan dengan baseline |
| Variabel Eksternal | Menguji apakah cuaca, hari besar, musim, inflasi, atau variabel pasokan membantu meningkatkan kemampuan prediksi; tidak otomatis diasumsikan sebagai penyebab |
| Anomaly Detection | Mendeteksi perubahan harga yang tidak biasa dibanding pola historis suatu komoditas/pasar |
| Early Warning | Status sederhana seperti Normal – Waspada – Tinggi berdasarkan kombinasi kenaikan harga, volatilitas, anomaly, dan forecast; aturan harus transparan |
| Price Surge Alert | Peringatan seperti: "Harga cabai merah meningkat signifikan dalam 7 hari terakhir pada beberapa pasar dan diperkirakan masih berada pada level tinggi." |
| Commodity Risk Map | Matriks komoditas × pasar untuk menunjukkan komoditas/pasar yang sedang mengalami kenaikan atau volatilitas tinggi |
| Seasonal Insight | Menganalisis pola harga menjelang Ramadan, Idulfitri, Natal/Tahun Baru atau periode tertentu berdasarkan historical data |
| Public Dashboard | Tampilan sederhana untuk masyarakat: Harga Hari Ini → Cari Komoditas → Bandingkan Pasar → Tren → Prediksi → Alert |
| Government/Analyst View | Tampilan lebih dalam untuk Dinas terkait, pengelola pasar, dan peneliti |

---

## 2. Arsitektur Pengguna & Fleksibilitas Antarmuka

Sistem menyajikan dua perspektif tampilan yang saling melengkapi namun inklusif bagi seluruh lapisan pengguna:

```mermaid
flowchart TD
    Root["HargaWatch Surabaya"] --> Public["Tampilan Publik & UMKM<br/>Route: /"]
    Root --> Analyst["Tampilan Analisis & Peringatan Dini<br/>Route: /early-warning & /forecasting"]

    subgraph PUB_FEAT ["Fitur Barometer Publik"]
        P1["Barometer Rata-Rata Harga Kota Hari Ini"]
        P2["Filter Spasial Wilayah (Pusat, Timur, Selatan, Utara)"]
        P3["Labeling Transparan: [Pasar Induk] vs [Pasar Lingkungan]"]
        P4["Smart Shopping Basket (Kalkulasi Net Savings Keranjang)"]
    end

    subgraph ANA_FEAT ["Fitur Analisis & Peringatan Dini"]
        A1["Matriks Risiko Komposit EWS 100-Poin"]
        A2["Proyeksi Kuantil Ketidakpastian (p10, p50, p90)"]
        A3["Sinyal Transmisi Harga Grosir Keputran (Lag 1-3d)"]
        A4["Ekspor Ringkasan Anomali Pasar (PDF & CSV)"]
    end

    Public --> PUB_FEAT
    Analyst --> ANA_FEAT
```

### 2.1 Penanganan Karakteristik Pasar Keputran (Transparansi, Bukan Karantina Paksa)
* **Konteks Data:** Petugas survei SISKAPERBAPO mencatat harga di Pasar Keputran dalam **satuan eceran standar (per kg)**, dan masyarakat nyata tetap bertransaksi di sana dalam skala kecil maupun besar.
* **Solusi Transparansi Pasar:**
  * Sistem **tidak menyembunyikan (*hard quarantine*)** Pasar Keputran.
  * Sebagai gantinya, sistem memberikan **label kategori pasar yang jelas**:
    * `[Pasar Induk / Grosir]` untuk Pasar Keputran.
    * `[Pasar Lingkungan / Eceran]` untuk 5 pasar lainnya (Tambahrejo, Wonokromo, Genteng, Pucang Anom, Soponyono).
  * Pengguna diberikan kebebasan menggunakan filter: opsi membandingkan seluruh pasar, atau hanya membandingkan antar-pasar lingkungan terdekat.

### 2.2 Inklusivitas Akses Fitur Peringatan Dini
* Fitur peringatan dini dirancang **inklusif untuk semua pihak**:
  * **Masyarakat umum:** Mengetahui komoditas yang diproyeksikan akan naik dalam beberapa hari ke depan agar dapat merencanakan belanja dapur lebih awal.
  * **Pelaku UMKM:** Mengantisipasi kenaikan harga bahan baku utama untuk penyesuaian porsi atau penetapan harga jual.
  * **Pemerhati / Analis Kebijakan:** Memantau pasar mana yang mengalami turbulensi ekstrem sebagai bahan telaah kebijakan intervensi pasar.

---

## 3. Ruang Lingkup Sistem (Scope Matrix)

| Komponen | In-Scope (Spesifikasi & Sasaran) | Out-of-Scope (Batasan Sistem) |
| :--- | :--- | :--- |
| **Cakupan Pasar** | 6 Pasar Resmi di Surabaya: Wonokromo, Tambahrejo, Genteng, Pucang Anom, Soponyono, dan Keputran. | Ritel modern (Supermarket/Minimarket) atau pasar liar non-resmi. |
| **Cakupan Komoditas** | Seluruh 37 komoditas pangan yang tercatat pada sistem resmi SISKAPERBAPO Surabaya. | Komoditas non-pangan atau barang impor non-kebutuhan pokok. |
| **Model Peramalan** | Arsitektur peramalan berjenjang (GBDT Kuantil untuk komoditas volatil; *Naive Baseline* untuk komoditas berpagu harga regulasi). | Model deep learning kompleks yang *overfitting* pada data konstan. |
| **Fitur Prediktor** | Lags harga lokal, sinyal transmisi Pasar Induk Keputran (Lag 1–3 hari), dan kalender keagamaan (Ramadan/Idulfitri). | Fitur cuaca (ERA5) dan inflasi BPS (di-ablate dari model final karena tidak terbukti menambah akurasi). |
| **Early Warning** | Skor bahaya komposit 100-poin (Tren, Volatilitas, Keputran, ML) + Notifikasi otomatis Telegram. | Sistem dispatching otomatis atau integrasi fisik ke sistem logistik. |
| **Antarmuka Web** | Web responsif berbasis Next.js 15, peta interaktif Leaflet, chart tren kuantil, dan unduh ringkasan ringkas. | Payment gateway, keranjang belanja online untuk transaksi fisik, atau pemesanan kurir. |

---

## 4. Spesifikasi Machine Learning: Arsitektur Berjenjang Berbasis Bukti Empiris EDA

Penentuan arsitektur pemodelan per komoditas **tidak didasarkan pada asumsi subjektif**, melainkan ditegakkan secara kuantitatif melalui **Exploratory Data Analysis (EDA) dan pengujian empiris walk-forward backtest**:

```mermaid
flowchart TD
    Data["Data Historis Komoditas (fact_harga_pasar)"] --> MetricEval{"Evaluasi Metrik Empiris EDA<br/>(% Zero-Change, CV, Backtest WAPE)"}

    MetricEval -->|Zero-Change >= 80% / Parsimony < 3%<br/>Baseline Robust| T1["TIER 1: Baseline Robust (30 Komoditas)<br/>29 Naive Last Value + 1 Naive 7d SMA"]
    MetricEval -->|Zero-Change < 50% & CV > 0.08<br/>GBDT WAPE >= 3% Lebih Baik| T2["TIER 2: ML-Enhanced GBDT (7 Komoditas)<br/>XGBoost / CatBoost Quantile (p10, p50, p90)"]

    T1 --> Out1["Baseline Deterministik Bebas Overfit<br/>Zero Compute + Diffusion Cone"]
    T2 --> Out2["Proyeksi Direct H+7 + Persistence Anchor H+1..14<br/>Pita Kuantil Ketidakpastian (p10, p50, p90)"]
```

### 4.1 Kriteria Kuantitatif Pembagian Jenjang (Two-Tier Parsimony Framework)

#### A. Tier 1: Komoditas Stabil, Berpagu HET, & FMCG (30 Komoditas — Baseline Robust)
* **Kriteria Empiris:**
  * Pergerakan harga jarang berubah atau sangat stabil, maupun tidak melewati aturan *Parsimony* ($\ge 3\%$ perbaikan WAPE relatif dibanding baseline).
  * Termasuk bahan pokok berpagu (Beras Premium/Medium, Minyak Goreng Curah/Kemasan/MINYAKITA, Gula Kristal Putih), daging/perikanan stabil, serta produk pabrikan (Indomie, Susu Kental Manis, Garam Beryodium).
* **Arsitektur Model:** **29 `Naive Last Value`** ($\hat{y}_{t+h} = y_t$) dan **1 `Naive 7d SMA`** (Susu Kental Manis Merk Bendera ID 20) dengan kerucut difusi ketidakpastian.

#### B. Tier 2: Komoditas Volatil & Musiman (7 Komoditas — ML-Enhanced GBDT Quantile)
* **Kriteria Empiris EDA & Backtest:**
  * Uji empiris *Walk-Forward Backtesting* (`scripts/run_unified_retraining.py`) membuktikan model GBDT menghasilkan WAPE minimal $3\%$ relatif lebih rendah dibanding baseline.
* **7 Komoditas Champion Aktif (`models/forecasting/registry.json`):**
  * Cabe Rawit Merah (ID `50`, XGBoost p50, WAPE `14.35%`)
  * Cabe Merah Keriting (ID `37`, CatBoost p50, WAPE `13.61%`)
  * Cabe Merah Besar (ID `38`, CatBoost p50, WAPE `13.39%`)
  * Tomat Merah (ID `46`, XGBoost p50, WAPE `11.65%`)
  * BUNCIS (ID `48`, XGBoost p50, WAPE `10.42%`)
  * Bawang Merah (ID `39`, CatBoost p50, WAPE `8.0%`)
  * Telur Ayam Ras (ID `16`, XGBoost p50, WAPE `2.97%`)
* **Arsitektur Model:** GBDT Kuantil ($\alpha = 0.10, 0.50, 0.90$) pada target H+7 dengan *Monotone Rearrangement*.
* **21 Fitur Terpilih:** Lag lokal (`price_current`, lag 1, 2, 3, 7, 14), *rolling statistics* (7d, 14d, delta 1d/7d), transmisi harga Keputran (`keputran_price_lag_1`, `2`, `3`), identitas `pasar_id`, serta 5 fitur kalender target (`target_bulan`, libur nasional, Ramadan, Pra-Ramadan, H-Idulfitri) — tanpa fitur cuaca BMKG.

---

## 5. Sistem Peringatan Dini (EWS 100-Point Formula & Evaluasi Terbuka)

### 5.1 Formulasi Skor Komposit EWS
Sistem menghitung total skor bahaya $0 - 100$ per komoditas dan pasar setiap hari:

$$\text{Skor EWS} = \text{Pilar}_1 (20) + \text{Pilar}_2 (20) + \text{Pilar}_3 (20) + \text{Pilar}_4 (40)$$

| Pilar | Bobot | Indikator yang Diukur | Dasar Evaluasi |
| :--- | :---: | :--- | :--- |
| **Pilar 1: Tren Historis** | 20 | Kenaikan harga 7 hari terakhir ($\Delta \ge 10\% \to 20\text{ pt}$) | Momentum lonjakan jangka pendek yang sedang berlangsung. |
| **Pilar 2: Volatilitas Pasar** | 20 | Rasio standar deviasi 7d terhadap 30d ($\text{Ratio} \ge 1.5 \to 20\text{ pt}$) | Deteksi lonjakan fluktuasi di atas pola historis normal. |
| **Pilar 3: Disparitas Keputran** | 20 | Selisih harga eceran vs Pasar Induk Keputran menipis/negatif | Indikasi pengetatan pasokan di tingkat grosir yang akan merembet ke eceran. |
| **Pilar 4: Proyeksi Bahaya ML** | 40 | Proyeksi model kuantil p90 naik tajam ($\Delta \ge 10\% \to 40\text{ pt}$) | Skenario risiko terburuk dari proyeksi masa depan. |

### 5.2 Klasifikasi Status dan Sifat Evaluasi Metrik
Berdasarkan hasil kalibrasi pada data historis:

| Status Risiko | Rentang Skor | Karakteristik Metrik | Implikasi bagi Pengguna |
| :--- | :---: | :--- | :--- |
| 🟢 **NORMAL** | $0 - 39$ | Fluktuasi harga dalam batas wajar. | Kondisi pasar kondusif untuk belanja rutin. |
| 🟡 **WASPADA** | $40 - 69$ | **High-Recall Screening ($\text{Recall} \ge 80\%$)**.<br/>Sensitif menjaring indikasi awal kenaikan harga. | Sinyal awal bagi konsumen dan pedagang untuk memantau pergerakan harga. |
| 🔴 **SIAGA TINGGI** | $70 - 100$ | **High-Precision Alert ($\text{Precision} \approx 65\%$, FAR Rendah)**.<br/>Menghindari alarm palsu (*alarm fatigue*). | Memicu notifikasi otomatis bot Telegram; rekomendasi evaluasi pasar. |

---

## 6. Spesifikasi Kebutuhan Fungsional Per Halaman Web (`web/`)

### 6.1 Route `/` — Barometer Harga Publik & Smart Shopping Basket
1. **Headline Barometer:** Rata-rata harga komoditas pangan Kota Surabaya hari ini beserta indikator perubahan terhadap hari sebelumnya.
2. **Filter Spasial Wilayah:** Navigasi cepat memfilter pasar berdasarkan zona Surabaya (Pusat, Timur, Selatan, Utara).
3. **Penyajian Rekomendasi Harga Termurah:**
   * Menampilkan pasar dengan harga terendah disertai label transparan jenis pasar (`[Pasar Lingkungan]` atau `[Pasar Induk]`).
4. **Smart Shopping Basket (Kalkulasi Net Savings):**
   * Pengguna dapat memilih kombinasi komoditas belanja harian/mingguan (misal: Beras + Minyak + Telur + Daging).
   * Sistem menghitung total biaya belanja di tiap pasar dan menampilkan potensi penghematan bersih dibanding rata-rata kota.

### 6.2 Route `/peta` — Distribusi Spasial 6 Pasar Surabaya
1. **Peta Interaktif GIS (Leaflet):** Sebaran 6 pasar Kota Surabaya dengan penanda warna sesuai status stabilitas harga.
2. **Panel Informasi Pasar:** Menampilkan daftar komoditas lengkap, harga terkini, dan status tren pada pasar yang dipilih.

### 6.3 Route `/forecasting` — Proyeksi Harga Jangka Pendek
1. **Visualisasi Pita Ketidakpastian:**
   * Garis data aktual historis (30 hari terakhir).
   * Proyeksi median p50 untuk estimasi nilai tengah.
   * Shaded band p10 hingga p90 untuk komoditas Tier 1 volatil guna memperlihatkan batas risiko fluktuasi harga.
2. **Selector Fleksibel:** Dropdown pemilihan komoditas dan pasar.

### 6.4 Route `/early-warning` — Pusat Peringatan Dini & Analisis Pasar
1. **Matriks Risiko (Heatmap Grid):** Grid Komoditas $\times$ Pasar dengan visualisasi warna hijau (Normal), kuning (Waspada), dan merah (Siaga Tinggi).
2. **Feed Peringatan Harian:** Ringkasan komoditas dan pasar yang sedang mengalami anomali harga beserta faktor pemicunya.
3. **Fitur Ekspor Mandiri:**
   * Tombol **`[Unduh Ringkasan Pasar (PDF)]`** untuk menghasilkan dokumen cetak formal berisi komoditas yang memerlukan perhatian khusus.
   * Tombol **`[Export CSV]`** untuk memfasilitasi analisis mandiri oleh masyarakat, akademisi, maupun analis.

---

## 7. Persyaratan Non-Fungsional & Integritas Data

### 7.1 Aturan Imputasi Bebas *Lookahead Bias*
* Tabel `fact_harga_pasar` mengelola dua kolom harga:
  * `harga_asli`: Observasi lapangan murni (berisi `NULL` pada hari libur/kosong). Ditampilkan pada antarmuka harga hari ini.
  * `harga_imputasi`: Data kontinu hasil pengisian maju (*forward-fill* murni dengan batasan maksimal 7 hari: `ffill(limit=7)`). Digunakan secara eksklusif untuk perhitungan fitur time-series.
* **Dilarang keras** menggunakan interpolasi linier atau backward-fill yang membocorkan informasi masa depan ke masa lalu.

### 7.2 Non-Winsorization (Mempertahankan Outlier Alami)
* Lonjakan harga ekstrem (misal cabai rawit melonjak ke Rp 90.000/kg) **tidak dipotong (non-winsorized)**, karena lonjakan tersebut merepresentasikan sinyal pasar riil yang wajib dipelajari model dan dideteksi EWS.

### 7.3 Pipeline Eksekusi On-Premise
* Scraping SISKAPERBAPO dijalankan secara *on-premise* melalui Windows Task Scheduler setiap pagi (pukul `07:00` WIB + `AtLogOn` via `scripts/setup_task_scheduler.ps1`) guna menjamin keandalan akses terhadap endpoint resmi tanpa terhalang Cloudflare WAF.

---

## 8. Agentic Acceptance Criteria (Definisi Selesai / DoD Mesin)

Kriteria kelulusan teknis yang dapat diverifikasi secara otomatis:

| Kode AC | Kriteria Kelulusan Biner | Metode Verifikasi | Status |
| :---: | :--- | :--- | :---: |
| **AC-01** | Seluruh unit test integritas data, feature engineering, model forecasting, dan EWS lulus tanpa kegagalan. | Eksekusi terminal: `pytest tests/` berakhir dengan **exit code 0** (`111 passed, 1 skipped` saat `RUN_INTEGRATION != 1`). | ✅ **LULUS** |
| **AC-02** | Frontend Next.js berhasil di-compile dan di-bundle untuk mode produksi tanpa error sintaksis/tipe. | Eksekusi terminal: `npm --prefix web run build` berakhir dengan **exit code 0** (`9/9 static pages generated`). | ✅ **LULUS** |
| **AC-03** | Labelisasi transparan `[Pasar Induk]` vs `[Pasar Lingkungan]` terpasang dan filter pasar berfungsi di UI `/`. | Pengujian komponen antarmuka web dan assertion filter pasar. | 🟡 *Dalam Penerapan* |
| **AC-04** | Pipeline peramalan harian mengekspor proyeksi H+1 s.d H+14 untuk seluruh 37 komoditas SISKAPERBAPO ke Supabase. | Verifikasi record pada tabel `fact_forecast` untuk seluruh 37 ID komoditas (2.912 baris ramalan + 215 baris EWS). | ✅ **LULUS** |
| **AC-05** | Generator peringatan teks menyusun pesan Markdown dengan data valid dan lulus uji pengiriman Telegram. | Eksekusi `tests/test_alerting.py` lulus dengan verifikasi payload pesan. | ✅ **LULUS** |

---

*Dokumen PRD v2.0 ini menjadi acuan spesifikasi resmi yang selaras dengan temuan empiris data dan kebutuhan nyata pengguna.*
