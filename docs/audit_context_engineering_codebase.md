# Audit Menyeluruh Kebersihan Codebase & Risiko *Context Engineering* — HargaWatch Surabaya

**Tanggal Audit:** 29 November 2026  
**Branch Saat Audit:** `main` (1 commit ahead of `origin/main`, commit `4f54c40`)  
**Cakupan:** Seluruh direktori proyek (total **326 file** terlacak Git ditambah file lokal *untracked*/*gitignored*, di luar `node_modules/`, `.next/`, `.venv/`, `.git/`, dan `__pycache__/`).

---

## 1. Ringkasan Eksekutif

Codebase HargaWatch Surabaya sudah memiliki inti produksi yang fungsional (7 model ML *champion* di `models/forecasting/registry.json`, 30 *baseline*, 112 unit/integration tests pada `pytest tests --collect-only -q`, dan frontend Next.js 15 di `web/`). Namun, akumulasi artefak eksperimen, sisa orkestrasi multi-agent, dokumentasi yang tidak ikut diperbarui setelah perubahan arsitektur (38 → 37 komoditas, LightGBM → XGBoost/CatBoost, pembuangan fitur cuaca BMKG, serta transisi *autoresearch* → `run_unified_retraining.py`), dan aset publik yang menumpuk menimbulkan **polusi *context engineering* yang tinggi**.

Jika AI coding agent atau pengembang baru membaca codebase saat ini, mereka berisiko tinggi mengambil asumsi yang salah—mulai dari menjalankan perintah destruktif (`git reset --hard HEAD` dari `program.md`), membaca konfigurasi *champion* model yang salah (`config/commodities.json`, `web/src/lib/registrySummary.json`), memuat model yatim (`lightgbm_50_h7.pkl`), hingga tertipu oleh kode dan tes yang seolah aktif padahal mati atau usang.

### Peta Ukuran & Kepadatan File per Direktori Utama

| Direktori / Lokasi | Jumlah File (Disk) | Ukuran Total | Status Git Utama | Risiko Utama |
|---|---:|---:|---|---|
| `data/` | 47 | 259,35 MB | Sebagian besar *ignored*; `dim_*.csv`, `inflasi/*.csv`, `koordinat_pasar.csv` *tracked*; `interim/` *untracked* | File cache basi & sisa pra-konsolidasi |
| `notebook/` | 20 | 12,99 MB | 20/20 *tracked* | Notebook era 38 komoditas, *broken import*, duplikat `dim_kalender.csv` |
| `models/` | 18 | 9,76 MB | 17/18 *tracked* (15 `.pkl`, `registry.json`, `.gitkeep`) | **8 dari 15 `.pkl` adalah yatim** (tidak dipakai `registry.json`) |
| `web/` | 86 | 9,28 MB | Sebagian besar *tracked*; `.env.local` & `tsconfig.tsbuildinfo` *ignored* | **38/40 aset `web/public/` tak terpakai (~6,43 MB)** + komponen/tes mati |
| `docs/` | 29 | 1,18 MB | `.md` & `stitch/` *tracked*; 4 `.docx` & 1 `.svg` *ignored* | Kontradiksi pasar (**Pabean** vs **Soponyono**), tier terbalik, mock/blueprint tanpa penanda |
| `artifacts/` | 1 | 0,97 MB | *Ignored* via `*.pkl` (folder tak ada di `.gitignore`) | Duplikat lokal W&B `lightgbm_50_h7.pkl` |
| `brand/` | 82 | 0,85 MB | 82/82 *tracked* | Aset mentah (`*-raw.png`), konsep awal, tak terhubung ke `web/src/` |
| `wandb/` | 128 | 0,64 MB | *Ignored* | Sisa run lama + risiko *Python module shadowing* `import wandb` |
| `.agents/` | 119 | 0,47 MB | *Ignored* | 27 subfolder briefing/handoff lama (Sept 2026) yang mengotori pencarian disk non-gitignore |
| `scratch/` | 48 | 0,39 MB | *Ignored* | 48 skrip patch/resolve sekali pakai & dump teks inspeksi |
| `src/` | 35 | 0,31 MB | 35/35 *tracked* | Beberapa modul yatim/legacy & bug path (`download_inflasi_bps.py`, `features.py`) |
| `scripts/` | 20 | 0,19 MB | 19 *tracked*, 1 *untracked* (`experiments/`) | Jalur orkestrasi ganda, skrip *superseded*, skrip riset `torch` |
| `tests/` | 19 | 0,11 MB | 19/19 *tracked* | `test_pipeline_integration.py` menguji kolom DB punah (lolos karena *skip*) |
| `experiments/` | 3 | 0,06 MB | **3/3 *tracked*** | Snapshot benchmark lama (ID 50 masih tercatat *Naive*) |
| `<root>` | 11 | 0,03 MB | `.env` *ignored*; lainnya *tracked* | **`program.md` berbahaya**, `AGENTS.md` & `README.md` tidak sinkron sebagian |
| `logs/` | 2 | 0,02 MB | *Ignored* | Log eksperimen lama (`automated_experiments.log`, `parallel_experiments.log`) |
| `config/` | 2 | 0,01 MB | 2/2 *tracked* | `commodities.json` desinkronisasi 5 model; `config.yaml` tak pernah dibaca kode |

---

## 2. Temuan Kritis: Polusi Langsung pada *Context Engineering* (Prioritas P0)

File-file di bawah ini secara langsung dibaca oleh AI coding agent (atau masuk ke konteks pencarian IDE/grep) dan memuat **instruksi destruktif** atau **fakta yang bertentangan dengan konfigurasi produksi (`models/forecasting/registry.json`)**.

### 2.1. Instruksi Otonom Usang & Berbahaya
- **`program.md`** (*tracked*, 102 baris):
  - Memuat instruksi *"Autoresearch Program"* (paradigma Karpathy loop) yang memerintahkan agen hanya menyunting `src/models/autoresearch_sandbox.py`, memodifikasi `experiments/autoresearch/results.tsv`, serta mengeksekusi **`git commit -am`** (baris 43) dan **`git reset --hard HEAD`** (baris 48, 101).
  - **Konflik:** Bertentangan total dengan `AGENTS.md` §6.3 (retraining resmi lewat `scripts/run_unified_retraining.py`) dan §8 (larangan `git reset --hard` dan commit langsung ke `main`). Papan skor di baris 58–66 & 84 juga basi (mis. ID 50 ditulis WAPE `14.97%` padahal `registry.json` mencatat `14.35%`, serta masih mempromosikan `LightGBM Quantile`).

### 2.2. Sumber Kebenaran Model yang Terpecah (*Split-Brain Configuration*)
Saat ini terdapat **4 file berbeda** yang mengklaim daftar model *champion*, dan 3 di antaranya tidak cocok dengan `registry.json` produksi (7 model aktif: 4 `XGBoost p50` untuk ID 50, 16, 46, 48; 3 `CatBoost p50` untuk ID 39, 38, 37; **0 LightGBM**; 29 `Naive Last Value`; 1 `Naive 7d SMA` untuk ID 20):

| File Sumber | Status | Ketidaksesuaian Terhadap `models/forecasting/registry.json` |
|---|---|---|
| **`config/commodities.json`** | *Tracked* | Penomoran `tier: 1/2/3` terbalik dari `AGENTS.md`, dan **5 `champion_model` salah**: ID 28 tertulis `XGBoost p50` (aktual: `Naive Last Value`), ID 43 `LightGBM p50` (aktual: `Naive Last Value`), ID 46 `Naive Last Value` (aktual: `XGBoost p50`), ID 37 `Naive Last Value` (aktual: `CatBoost p50`), ID 38 `XGBoost p50` (aktual: `CatBoost p50`). |
| **`web/src/lib/registrySummary.json`** | *Tracked* | **Dead file** (`0` import di `web/src/`). Berisi snapshot basi 11–23 Okt 2026 dengan SHA-256 `1B8C6BB1612B...` (berbeda dari `registry.json` `14ABBB2C10D8...`). |
| **`experiments/automated_benchmarks_all_commodities.json`** | *Tracked* | Berisi 1.991 baris hasil run lama; mencantumkan `Naive Last Value` sebagai pemenang ID 50, berlawanan dengan `registry.json`. Karena ter-track di Git, selalu muncul di hasil pencarian grep/IDE. |
| **`experiments/autoresearch/live_status.json` & `results.tsv`** | *Tracked* | Catatan eksperimen TiDE/Deep-GBDT/CatBoost tanggal 23–26 Okt 2026 yang sudah tidak dipakai. |

### 2.3. Artefak Model `.pkl` Yatim (*Orphaned Binaries*)
Meskipun `.gitignore` baris 30–31 mencantumkan `models/**/*.pkl` dan `*.pkl`, terdapat **15 file `.pkl` yang ter-track paksa di Git** di dalam `models/forecasting/`—padahal hanya **7** yang direferensikan oleh `models/forecasting/registry.json` (dan `AGENTS.md` §5.2 keliru menyebut ada *10* champion `.pkl`):
- **8 `.pkl` yatim (*tracked*, tidak dirujuk `registry.json`):**
  - `models/forecasting/catboost_16_h7.pkl` (268.584 B)
  - `models/forecasting/catboost_46_h7.pkl` (356.759 B)
  - `models/forecasting/catboost_50_h7.pkl` (357.487 B)
  - `models/forecasting/xgboost_38_h7.pkl` (974.116 B)
  - `models/forecasting/xgboost_28_h7.pkl` (533.141 B)
  - `models/forecasting/lightgbm_10_h7.pkl` (1.009.524 B)
  - `models/forecasting/lightgbm_43_h7.pkl` (976.300 B)
  - `models/forecasting/lightgbm_50_h7.pkl` (1.017.746 B — masih di-hardcode oleh `notebook/05_ews_calibration_and_synthesis.ipynb` cell 7)
- **Duplikat lokal:** `artifacts/forecast-model-50-h7-v0/lightgbm_50_h7.pkl` (1.017.746 B, hash SHA-256 identik `65fb765a...` dengan `models/forecasting/lightgbm_50_h7.pkl`). Folder `artifacts/` belum terdaftar di `.gitignore` (hanya file `.pkl`-nya terabaikan oleh `*.pkl`).

### 2.4. Sisa Kerja AI, Scratch, & *Module Shadowing*
- **`.agents/`** (119 file di 27 subfolder, ~0,47 MB, *gitignored*): Sisa sesi orkestrasi multi-agent tanggal 20–21 Sep 2026 (`auditor_1`, `challenger_*`, `explorer_*`, `orchestrator_*`, `reviewer_*`, `teamwork_preview_*`, `ORIGINAL_REQUEST.md`, plus skrip `.py` uji coba). Penuh klaim 38 komoditas serta referensi file yang sudah hilang (`docs/forecasting_planning.md`, `docs/audit_report.md`). Meski di-ignore Git, alat/skrip berbasis `rglob` tanpa filter `.gitignore` tetap mengindeksnya.
- **`scratch/`** (48 file + `__pycache__`, ~0,39 MB, *gitignored*): Skrip patch sekali pakai (`patch_*.py`, `resolve_*.py`, `update_*.py`, `audit_all_md.py`) dan dump teks (`inspected_*.txt`, `fontlist-v390.json`) dari Okt–Nov 2026.
- **`wandb/`** (128 file, ~0,64 MB, *gitignored*): Sisa log lokal W&B Okt 2026. **Bahaya teknis:** keberadaan direktori `./wandb/` di root proyek dapat menyebabkan *Python module shadowing* terhadap `import wandb` (terbukti dari komentar defensif di `src/models/train_production.py` baris 57: `"or shadowed by local directory"`).
- **`logs/`** (2 file, ~0,02 MB, *gitignored*): `automated_experiments.log` & `parallel_experiments.log` (log eksperimen lama, bukan `daily_pipeline.log`).

---

## 3. Audit Dokumentasi & Instruksi Proyek (`AGENTS.md`, `docs/`, `*/README.md`)

### 3.1. Kontradiksi Konseptual & Operasional pada Dokumen Inti

| Dokumen | Status Git | Temuan Ketidaksesuaian (Berbasis Bukti) | Dampak |
|---|---|---|---|
| **`AGENTS.md`** | *Tracked* | §5.2 menyebut `"10 champion .pkl blobs"` (aktual: 7 di `registry.json`, 15 di Git); §4 merujuk `./README_dev.md` (**tidak ada**); §7 & §9 menyebut `94+` / `90 passed` tests (aktual: **112 tests**). | Sedang |
| **`docs/forecasting_methodology.md`** | *Tracked* | Baris 12, 47, 50 menyebut pasar **"Pabean"** alih-alih **"Soponyono"** (dan klaim sejarah Pabean/Pucang Anom terbalik dari `laporan_eda_komprehensif.md`); baris 25–26, 37–38, 79, 95 menyebut **6 komoditas Jalur B + Bawang Putih** (bukan 7 ML tanpa Bawang Putih); baris 87 masih mencantumkan **fitur cuaca BMKG** (`rain_sum_14d`, `rain_lag_28d`) padahal sudah dibuang (`include_weather=False`). | **Tinggi** |
| **`docs/EWS_methodology.md`** | *Tracked* | Baris 12 menyebut 6 pasar termasuk **"Pabean"**; diagram baris 114–115 menyebut `6 Komoditas Volatil` & `31 Komoditas Stabil`; baris 185 memuat path absolut Windows `file:///d:/ARFI/...`. | **Tinggi** |
| **`docs/PRD_HargaWatch_v2.md`** | *Tracked* | Baris 129–167 memakai **definisi Tier terbalik & lama** (`TIER 1: GBDT Kuantil 3 komoditas`, `TIER 2: Naive`, `TIER 3: Constant`), berlawanan dengan `AGENTS.md`; baris 251 menyebut `94 passed`; baris 8 berisi path lokal brain agent (`file:///c:/Users/...`). | **Tinggi** |
| **`docs/panduan_operasional.md`** | *Tracked* | Baris 113–123 menyebut Task Scheduler bernama `HargaWatch_Daily_Pipeline` pukul `06:00` menjalankan `run_pipeline.bat`. Faktanya `scripts/setup_task_scheduler.ps1` mendaftarkan task `"HargaWatch Update Harian"` pukul **`07:00`** (+ `AtLogOn`) via `run_background.vbs` → `update_catchup_task.cmd`. Baris 208 mengulang klaim `10 .pkl`. | **Tinggi** |
| **`docs/ARCHITECTURE.md`** | *Tracked* | Diagram Mermaid baris 87 menulis `fact_prediksi_harga` (seharusnya `fact_forecast`); baris 203 merujuk `scripts/run_wandb_experiment.py` (**tidak ada**). | Sedang |
| **`docs/daftar_komoditas.md`** | *Tracked* | Baris 20, 23, 37, 40, 41, 64 masih melabeli `*(Target Eksperimen)*` pada Daging Ayam Ras & Bawang Putih (keduanya memakai Naive), dan tidak melabeli 4 ML champion aktif (Cabe Merah Besar, Cabe Merah Keriting, Tomat Merah, Buncis). | Sedang |
| **`docs/reports/comprehensive_commodity_forecasting.md`** | *Tracked* | Duplikat/ekspor laporan benchmark `2026-11-01 00:10:19` yang angkanya sama dengan `docs/klasifikasi_hasil_forecasting.md` tanpa penanda dokumen primer/sekunder. | Sedang |
| **`docs/laporan_eda_komprehensif.md`** | *Tracked* | Sebagian besar akurat (termasuk Soponyono), namun jumlah baris berbeda antara baris 9 (`482.215`) dan baris 52 (`488.450`), serta tabel SHAP baris 192 masih memuat `target_is_weekend` yang sudah dihapus. | Rendah |

### 3.2. Dokumen Blueprint & Desain Lama (`docs/stitch/`) Tanpa Penanda Arsip yang Konsisten
Direktori `docs/stitch/` berisi **15 file *tracked*** (2 `.md`, 6 `.html`, 6 `.png`/`.svg`, dan `mockups/dashboard_stitch.html` 216,6 KB):
- **`docs/stitch/PROJECT_OVERVIEW.md`**: Memiliki banner `CATATAN STATUS BLUEPRINT` di baris 5, tetapi isinya menyebut *Global Multi-Market LightGBM Quantile Regression (WAPE 13.98%)*, menyebut `src/models/` masih draf, merujuk `ROADMAP.md` yang tidak ada, menulis skoring EWS `0–25` per pilar (aktual: `20/20/20/40`), dan memakai palet gelap `#0F172A` + font `Geist/Outfit` (berbeda dari `PRODUCT.md` `#004328` / `Plus Jakarta Sans`).
- **`docs/stitch/dokumentasi_perancangan_uiux.md`**: **Tidak memiliki banner blueprint/arsip sama sekali**, dan masih mengklaim model **`ARIMA + Prophet + LSTM Ensemble`** (baris 28, 88, 126) serta skenario fiktif *"Hujan Ekstrem BMKG Blitar (-34% Pasokan)"*.

### 3.3. Dokumen Lokal Pameran di `docs/` (Sudah *Gitignored*)
- 4 file binary Word: `docs/Dossier_Penguasaan_Teknis_HargaWatch_Pameran.docx`, `..._Final.docx`, `Hasil_Metode_Forecasting_dan_EWS_HargaWatch.docx`, `Naskah_Diseminasi_Produk_HargaWatch.docx`.
- `docs/system_architecture_diagram_v1_badge.svg` (17,5 KB).
- Kelimanya sudah aman di `.gitignore` baris 53–55, namun tetap memenuhi folder `docs/` di lingkungan kerja lokal (terutama versi draf `Dossier_..._Pameran.docx` yang sudah punya versi `_Final.docx`).

### 3.4. README Root & Subdirektori yang Basi
- **`src/analytics/README.md`** (baris 21): Mengklaim `load_raw_datasets` melakukan fallback ke generator *mock*—**bertentangan keras** dengan perilaku *fail-closed* `AGENTS.md` §6.5 dan `src/analytics/features.py` baris 204–213 (`raise RuntimeError` kecuali `HARGAWATCH_ALLOW_MOCK=1`).
- **`scripts/README.md`**: Tidak mendokumentasikan 10 skrip (termasuk entrypoint resmi `scripts/run_unified_retraining.py`), masih mempromosikan skrip usang `run_parallel_commodity_experiments.py`, dan mencantumkan **flag CLI fiktif** (`--komoditas-id` di `run_forecasting.py`, `--jendela` di `update_catchup.py`, `--commodities` di `run_parallel_commodity_experiments.py`).
- **`src/models/README.md`**: Menghilangkan **XGBoost** dari ringkasan model (hanya menyebut LightGBM/CatBoost), menyebut koreksi kuantil via *clipping* padahal `models.py` memakai *monotone rearrangement*, serta tidak mendokumentasikan `train_production.py` dan `autoresearch_sandbox.py`.
- **`web/README.md`**: Merujuk `src/data/mockData.ts` (**tidak ada**) dan mengklaim interval prediksi `"LightGBM/CatBoost"` tanpa XGBoost.
- **`README.md`**: Angka tes `94` (aktual `112`) dan sintaks blok Mermaid `ANALYTICS` rusak di baris 42–43 (tag `end` ganda).
- **`src/README.md`**: Angka tes tertinggal di `79 tests`.
- **`brand/README.md`**: Mengklaim seluruh kit PWA (`favicon-16/32/48.png`, `icon-192.png`, `site.webmanifest`, `head-snippet.html`) sudah tersalin ke `/web/public/`, padahal hanya `apple-touch-icon.png` dan `favicon.svg` (varian berbeda) yang ada di sana.

---

## 4. Audit Backend Python, Script Otomasi, Konfigurasi, & Tes

### 4.1. Script Yatim, *Superseded*, & Duplikasi Orkestrasi
1. **Orkestrasi Paralel Produksi (Risiko Drift):** Task Scheduler Windows aktif (`scripts/setup_task_scheduler.ps1` → `scripts/run_background.vbs` → `scripts/update_catchup_task.cmd`) memanggil `update_catchup.py` → `run_forecasting.py` → `generate_daily_alerts.py`, **bukan** lewat `run_pipeline.bat` → `scripts/run_daily_pipeline.py` yang didokumentasikan di README.
2. **`scripts/run_pipeline.sh`** (*tracked*, **Legacy / Tidak Lengkap**): Hanya menjalankan `python scripts/update_harian.py`; tidak menjalankan `run_forecasting.py` maupun `generate_daily_alerts.py`.
3. **`scripts/run_parallel_commodity_experiments.py`** (*tracked*, **Superseded**): Sudah digantikan oleh `scripts/run_unified_retraining.py`. Skrip lama ini hanya mencakup **30 komoditas** (melewatkan 7 ID prioritas `50, 39, 16, 10, 2, 13, 7`) dan jika dijalankan akan menimpa `registry.json` & benchmark dengan metodologi lama.
4. **`scripts/setup_rls_policies.py`** (*tracked*, **Yatim / Duplikat**): Tidak dirujuk di mana pun; kebijakan RLS `fact_forecast` dan `fact_early_warning` sudah tercakup penuh di `src/utils/setup_ml_tables.py` baris 58–70.
5. **`scripts/autoresearch/*`** (5 file *tracked*: `evaluator.py`, `fetch_upstream_weather.py`, `monitor.py`, `promote_champion.py`, `tournament_multi_horizon.py`): Pipeline riset offline untuk `program.md` & `autoresearch_sandbox.py`. Mengimpor `torch` (tidak ada di `requirements*.txt`) dan `tournament_multi_horizon.py:199` masih merujuk `data/raw/dim_kalender.json` yang tidak ada.
6. **`scripts/experiments/run_apple_to_apple_experiment.py`** (*untracked*, tidak di-ignore): Eksperimen ad-hoc membandingkan 6 arsitektur pada ID 39 & 50; juga bergantung pada `torch`.

### 4.2. Modul `src/`, Konfigurasi, & Bug Tersembunyi
- **Modul `src/` Yatim / Sisa Migrasi:**
  - `src/utils/tambah_kalender.py`: **Legacy 100%** (0 import di seluruh repo; digantikan `buat_kalender()` di `preprocessing_final.py`).
  - `src/models/anomaly_detector.py`: **Tidak dipakai produksi** (0 import di `src/`, `scripts/`, maupun `notebook/`; hanya diuji di `tests/test_anomaly_detector.py`, sementara `ingestion.py` memiliki `periksa_anomali()` sendiri).
  - `src/models/forecast_engine.py`: **Legacy notebook** (hanya dipakai notebook `forecast_*.ipynb` & `test_forecast_engine.py`, bukan `run_forecasting.py` maupun `run_unified_retraining.py`).
  - `src/models/autoresearch_sandbox.py`: **Hanya dipakai riset `scripts/autoresearch/`** (mengimpor `torch` di top-level, tidak memiliki unit test).
  - `src/analytics/eda_helpers.py`: **Hanya dipakai notebook EDA `00..06`** (0 pemakaian di `scripts/` atau tes).
  - `src/utils/data_quality.py`: **Hanya dipakai notebook lama `forecast_*.ipynb` & `test_data_quality.py`** (`run_forecasting.py` memakai `validate_and_sanitize_outputs()` sendiri).
- **Bug Fungsional / Path akibat Refaktor yang Tidak Tuntas:**
  - `scripts/update_catchup.py` baris 165 & 191: Menulis `import preprocessing_final as pf` dan `import download_inflasi_bps as dib` tanpa prefix `src.pipeline.`. Saat dijalankan, melempar `ModuleNotFoundError` yang tertelan blok `except Exception`.
  - `src/pipeline/download_inflasi_bps.py` baris 19: `BASE_DIR = Path(__file__).resolve().parent.parent` salah 1 level (mengarah ke `src/`, bukan root repo), dan output bantu baris 73 & 95 masih menyebut path lama `scripts/preprocessing_final.py`.
  - `src/analytics/features.py` baris 164: Fallback lokal membaca `data/external/cuaca/cuaca_surabaya.csv` yang **tidak ada** (hanya ada `cuaca_surabaya.json` dan `data/processed/fact_cuaca.csv`).
- **Konfigurasi & Dependensi Tak Sinkron:**
  - `config/config.yaml`: **0 pemakaian** di seluruh file `.py`/`.ts`/`.js` (`pyyaml` pun tidak ada di `requirements*.txt`).
  - `requirements-pipeline.txt` mencantumkan `supabase>=2.3.0` (tak pernah diimpor; semua akses DB memakai `psycopg2`).
  - `requirements-ml.txt` mencantumkan `Faker>=20.0.0` dan `nbconvert>=7.0` (0 import di kode `.py`), sebaliknya `torch` dan `shap` yang dipakai skrip riset/notebook tidak tercantum.

### 4.3. Test Suite yang Menyesatkan (*False Green*)
- **`tests/test_pipeline_integration.py`** (*tracked*): Baris 26 dan 39 menguji nama kolom skema Supabase yang sudah usang (`tanggal_prediksi`, `horizon_hari`, `harga_prediksi`, `batas_bawah`, `batas_atas`, `wape_historis`, `tanggal_evaluasi`, `skor_komposit`, `status_peringatan`, `rekomendasi_aksi`), sedangkan skema aktual memakai `tanggal`, `horizon`, `total_skor`, `status_warning`. Tes ini selalu ter-skip di CI (kecuali `RUN_INTEGRATION=1`), sehingga memberi rasa aman palsu.

---

## 5. Audit Data & Notebooks (`data/` dan `notebook/`)

### 5.1. Data Redundan & Usang
- **`notebook/data/processed/dim_kalender.csv`** (*tracked*, 2.439 baris s.d. `2026-09-04`): Duplikat mati dari `data/processed/dim_kalender.csv` (2.488 baris s.d. `2026-10-23`), dengan `0` referensi di seluruh kode dan notebook.
- **`data/processed/data_*_clean.csv` (5 pasar) & `data_produsen_clean.csv`** (*ignored*, ~30 MB): Sisa pra-konsolidasi per tanggal `2026-08-31` (Pasar Genteng tidak ada), `0` referensi di seluruh repo.
- **`data/processed/fact_forecast.csv` & `fact_early_warning.csv`** (*ignored*): Snapshot stale tanggal `2026-10-23` yang hanya berisi 7 komoditas x 7 hari (bukan 37 komoditas x 14 hari).
- **`data/raw/pasar/*` (36 file, ~200 MB, `max=2026-08-31`) & `data/raw/produsen/*`** (*ignored*): Arsip mentah awal (42 komoditas pra-filter). Menjalankan `preprocessing_final.py` terhadap data ini akan menimpa `fact_harga_pasar.csv` (`2026-10-23`) mundur ke `2026-08-31`.
- **`data/interim/apple_to_apple_results_komoditas_{39,50}.csv`** (*untracked*, **belum di-ignore**): Output hasil eksperimen ad-hoc Nov 2026.

### 5.2. Notebook Usang / Rusak (Seluruh 19 `.ipynb` *Tracked* di Git)
- **Kelompok Rusak (*Broken*) / Pra-Refaktor (6 notebook):**
  - `notebook/preprocessing_final.ipynb`: *Broken import* (`sys.path.append("../scripts")` lalu `import preprocessing_final`).
  - `notebook/forecasting_experiments.ipynb`: *Broken signature* (`train_and_forecast_commodity()` dipanggil tanpa argumen wajib `commodity_name` + `include_weather=True`).
  - `notebook/feature_engineering_eda.ipynb`: Merujuk path lama `scripts/ml/features.py` & `include_weather=True`.
  - `notebook/eda_pasar.ipynb`, `notebook/eda_produsen.ipynb`, `notebook/eda_silver.ipynb`: Eksplorasi awal langsung ke CSV raw/silver tanpa modul `src/`.
- **Kelompok *Template* Per-Komoditas Era Lama (6 notebook):**
  - `notebook/forecast_{bawang_merah,bawang_putih,beras,cabai_rawit,daging_ayam,telur_ayam}.ipynb`: Semuanya memakai `ForecastEngine` lama + `include_weather=True`; 3 di antaranya (Bawang Putih, Beras, Daging Ayam) sudah memakai *Naive* di produksi.
- **Kelompok EDA/Evaluasi Baru dengan Anomali (2 dari 7 notebook `00..06`):**
  - `notebook/06_evaluasi_forecasting_38_komoditas.ipynb`: Nama file, judul, dan variabel (`df_38`) menyesatkan karena menyebut **38 Komoditas**, padahal sel di dalamnya mem-parsing laporan **37 komoditas** (`klasifikasi_hasil_forecasting.md` & `registry.json`).
  - `notebook/05_ews_calibration_and_synthesis.ipynb`: Sel 7 masih meng-hardcode pemuatan model yatim `models/forecasting/lightgbm_50_h7.pkl` dan mengimpor `shap`.
  - *(Catatan: `notebook/00..04` aktif berbasis `eda_helpers`, hanya catatan markdown di `01_eda_hortikultura.ipynb` sel 0 yang masih menyebut LightGBM untuk ID 50).*

---

## 6. Audit Frontend (`web/`) & Aset Visual (`brand/`)

### 6.1. Aset Publik `web/public/` yang Tidak Terpakai (38 dari 40 File, ~6,43 MB)
Pelacakan terhadap seluruh kode di `web/src/` membuktikan hanya **2 file** di `web/public/` (`logo-symbol.svg` dan `landing/hargawatch-device-stack.png`) serta `web/src/app/favicon.ico` yang aktif dipakai aplikasi. Sisanya (**38 file**) tidak memiliki referensi di `web/src/`:
1. **Starter template Next.js (5 file, 0 referensi):** `file.svg`, `globe.svg`, `next.svg`, `vercel.svg`, `window.svg`.
2. **Gambar landing lama & screenshot statis (20 dari 21 file di `web/public/landing/`, ~5,42 MB, 0 referensi):**
   - `hargawatch-device-stack-old.png`
   - `HargaWatch Dashboard Mockup.png` (1,57 MB)
   - `HargaWatch Responsive Price Tracker Mockup.png` (1,41 MB)
   - `HargaWatch_Responsive_Price_Tracker_Mockup-removebg-preview.png`
   - `Iphone View.jpeg`, `Macbook View.jpeg`
   - 14 file capture statis `screen-{early-warning,forecasting,home,peta}-{crop,desktop,phone,phone-board,phone-crop}.png` (landing page kini menggunakan komponen interaktif langsung).
3. **Preview HTML & SVG diagram terpisah (4 file, ~1,05 MB):** `commodity_logos_preview.html` (984 KB), `preview_slide.html`, `hargawatch_architecture_clean.svg`, `hargawatch_architecture_slide_16x9.svg` (`0` referensi di `web/src/`).
4. **Duplikat logo & favicon (9 file):** 6 duplikat *byte-identical* dari `brand/` (`apple-touch-icon.png`, `hargawatch-horizontal.{png,svg}`, `hargawatch-stacked.{png,svg}`, `hargawatch-symbol.svg`) + 3 varian lama (`favicon.svg`, `logo.png`, `logo.svg`).

### 6.2. Dead Code, Test Usang, & Sisa Tooling di `web/`
- **Komponen mati (`0` import di `web/src/`):**
  - `web/src/components/EarlyWarningBadge.tsx`
  - `web/src/components/Sparkline.tsx` (`dashboard/page.tsx` memakai `<svg>` inline)
  - Sisa dead code internal: observer `[data-count]` di `LandingReveal.tsx:74` (`0` pemakaian di TSX) serta selector `.lw-frame`, `.lw-stats`, `.lw-table`, `.lw-bandphone`, `.lw-btn`, `.lw-link`, `.lw-section-head`, `.lw-lead`, `.lw-display`, `[data-slot="hero"]` di `landing.css`.
- **Fungsi/konstanta lib tak terpakai:** `web/src/lib/registrySummary.json` (dead file), `getLiveForecast` & `getLiveMultiCommodityTrends` (`dataService.ts`), serta `DEFAULT_MODEL_METRIC` (`regulatoryData.ts`).
- **Tes frontend usang (seluruhnya *tracked*, tidak terhubung di `web/package.json`):**
  - `web/test_features.js` (data mock lokal ID 1 & 2)
  - `web/tests/comprehensive_test.js` (menembak DOM lama `spatial-canvas`, `12.4%`)
  - `web/tests/deep_stitch_parity_test.js` (mencari `/logo.png` & teks `Proyek Kelompok`, `API: Update 10m Lalu`)
- **Artefak tooling:** `web/.impeccable/live/config.json` ikut *tracked* di Git padahal file `.impeccable/*` lain diabaikan di `web/.gitignore`.

### 6.3. Aset Eksplorasi di `brand/` (82 File *Tracked*, ~0,85 MB)
Tidak ada file di `brand/` yang diimpor oleh `web/src/` maupun `docs/`.
- **`brand/diagram-icons/`:** 20 dari 25 file tidak dipakai bahkan oleh `brand/arsitektur-sistem-hargawatch.html` sendiri—termasuk file mentah `char-{analis,dev,warga}-raw.png`, versi antara `char-*.png`, dan ikon `actor-*` / duplikat PNG.
- **`brand/concepts/`:** 7 dari 8 file (`concept-a-sentinel.png`, `concept-b-shield.*`, `concept-c-monogram.*`, `concepts_overview.*`) adalah eksplorasi konsep awal yang tidak dipakai.
- **`brand/variants/`:** 41 file export ikon/PWA yang tidak direferensikan oleh `web/src/`, disertai duplikasi internal (`favicon.svg` identik dengan `hargawatch-symbol-favicon.svg`, `favicon-32.png` identik dengan `hargawatch-symbol-favicon-32.png`).

---

## 7. Rencana Pembersihan & Sinkronisasi yang Direkomendasikan

Untuk memulihkan kebersihan *context engineering* tanpa merusak alur kerja aktif, berikut urutan aksi yang disarankan:

### Tahap 1 — Putus Sumber Racun Konteks Agen (Prioritas Tertinggi)
1. **Tangani `program.md` & `scripts/autoresearch/` + `experiments/`:** Hapus `program.md` (atau arsipkan dengan banner eksplisit `[ARCHIVED - DO NOT EXECUTE]` sambil menghapus instruksi `git reset --hard`), dan evaluasi pemindahan/penghapusan `experiments/*.json|tsv` serta `src/models/autoresearch_sandbox.py` bila fase *autoresearch* sudah selesai.
2. **Bersihkan 8 `.pkl` yatim dari Git:** Hapus dari indeks Git (`git rm` atau `git rm --cached` + hapus lokal) 8 `.pkl` yang tidak terdaftar di `models/forecasting/registry.json`, lalu perbaiki angka di `AGENTS.md` §5.2 & `docs/panduan_operasional.md` menjadi **7 champion `.pkl`**.
3. **Sinkronkan atau hapus sumber konfigurasi duplikat:** Hapus `web/src/lib/registrySummary.json` yang mati, perbaiki 5 entri + penomoran tier di `config/commodities.json` agar 100% mengikuti `registry.json` (atau jadikan `registry.json` + `dim_komoditas.csv` satu-satunya sumber kebenaran), serta hapus `config/config.yaml` bila memang tidak dibaca oleh kode mana pun.
4. **Perbaiki `.gitignore` & bersihkan workspace lokal:**
   - Tambahkan `data/interim/` dan `artifacts/` ke `.gitignore`.
   - Hapus folder lokal tak terpakai agar tidak mengotori pencarian non-gitignore dan menghindari *shadowing*: `.agents/`, `scratch/`, `wandb/`, `artifacts/`, `logs/`, serta file data stale `data/processed/data_*_clean.csv` & `notebook/data/processed/dim_kalender.csv`.

### Tahap 2 — Perbaiki & Bersihkan Kode Backend, Tes, dan Dokumentasi Inti
5. **Tutup dead code & bug tersembunyi di Python:**
   - Hapus skrip *superseded*/duplikat: `scripts/run_parallel_commodity_experiments.py`, `scripts/setup_rls_policies.py`, `src/utils/tambah_kalender.py`, dan `scripts/run_pipeline.sh` (atau lengkapi jika Linux masih dipakai).
   - Perbaiki bug import `scripts/update_catchup.py` (baris 165, 191), `BASE_DIR` `src/pipeline/download_inflasi_bps.py` (baris 19), fallback `cuaca_surabaya.csv` di `src/analytics/features.py`, serta satukan dokumentasi antara jalur `update_catchup_task.cmd` dan `run_daily_pipeline.py`.
   - Perbarui atau hapus `tests/test_pipeline_integration.py` agar skema kolom cocok dengan DDL produksi saat ini.
6. **Sinkronkan Dokumentasi Inti (`docs/` & `README`):**
   - Ganti semua penyebutan **Pabean** → **Soponyono**, perbaiki jumlah Jalur ML (**7 ML XGBoost/CatBoost + 30 Baseline**, **tanpa fitur cuaca**), perbaiki instruksi `src/analytics/README.md` agar *fail-closed*, hapus tautan mati (`README_dev.md`, `ROADMAP.md`, `run_wandb_experiment.py`), dan samakan jumlah tes (`112`).
   - Beri banner `[ARCHIVED]` atau hapus `docs/stitch/` (`dokumentasi_perancangan_uiux.md`, mockups HTML/PNG) dan arsipkan/rapikan notebook legacy (`preprocessing_final.ipynb`, `forecasting_experiments.ipynb`, `forecast_*.ipynb`, serta rename `06_evaluasi_forecasting_38_komoditas.ipynb`).

### Tahap 3 — Rampingkan `web/` & `brand/`
7. **Hapus aset & komponen yatim di `web/`:**
   - Hapus 38 file tak terpakai di `web/public/` (starter Next.js SVG, mockup/screenshot landing lama ~5,42 MB, preview HTML, dan duplikat logo), komponen `EarlyWarningBadge.tsx` & `Sparkline.tsx`, CSS tak terpakai di `landing.css`, `web/.impeccable/live/config.json`, serta 3 file tes usang (`web/test_features.js`, `comprehensive_test.js`, `deep_stitch_parity_test.js`).
8. **Rapikan `brand/`:** Pindahkan atau hapus aset mentah (`*-raw.png`, konsep awal `brand/concepts/`, varian yang tidak dipakai) sehingga hanya menyimpan master final yang benar-benar menjadi sumber identitas proyek.
