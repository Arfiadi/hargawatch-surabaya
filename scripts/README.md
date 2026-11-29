# Scripts & Production Orchestration Engine (`scripts/`)

Dokumentasi kontrak arsitektural, antarmuka CLI (*Command Line Interface*), batasan invariant (*system invariants*), serta protokol verifikasi untuk direktori `scripts/` pada sistem **HargaWatch Surabaya** berbasis **Elephant-Goldfish Model (EGM)**.

---

## Overview

Direktori `scripts/` merupakan lapisan orkestrator eksekutif (*Execution & Operational Layer*) yang bertanggung jawab menggerakkan seluruh siklus hidup data produksi HargaWatch Surabaya:
1. **Ingesti & Scraping Harian (On-Premise):** Menembus WAF Cloudflare SISKAPERBAPO Jawa Timur, menarik data harga 6 pasar strategis dan produsen, memvalidasi kualitas data, serta melakukan upsert ke Supabase PostgreSQL.
2. **Auto-Recovery & Catch-Up Ingestion:** Mendeteksi lubang data historis (*missing dates*) hingga 400 hari ke belakang dan melakukan backfill bertahap tanpa intervensi manual.
3. **Multi-Step Trajectory Forecasting ($H=1..14$):** Memuat artefak model champion terverifikasi, mengeksekusi rekayasa fitur dinamis (*zero lookahead bias*), dan menghasilkan interval ketidakpastian ($p_{10}, p_{50}, p_{90}$) untuk 37 komoditas pangan aktif.
4. **Adaptive Early Warning System (EWS):** Menghitung matriks risiko gabungan 4 pilar (Tren, Volatilitas dengan *plateau amnesia prevention*, Disparitas Spasial Grosir Keputran, dan Sinyal Bahaya Model ML).
5. **Stakeholder Alert Dispatching:** Mengevaluasi komoditas berstatus `WASPADA` dan `TINGGI`, memformat ringkasan krisis, dan mengirimkan notifikasi instan ke Bot Telegram Satgas Pangan.
6. **Unified Multi-Commodity Retraining:** Melatih ulang seluruh 37 komoditas aktif melalui *rolling-origin walk-forward backtesting* dengan *Parsimony Rule* ($\ge 3\%$ perbaikan WAPE relatif).

### System Boundaries
* **Hulu (*Upstream*):** Web portal SISKAPERBAPO Jatim, Open-Meteo ERA5 Reanalysis API, BPS Jawa Timur, dan model champion registry (`models/forecasting/registry.json`).
* **Hilir (*Downstream*):** Supabase PostgreSQL (`fact_harga_pasar`, `fact_harga_produsen`, `fact_cuaca`, `fact_forecast`, `fact_early_warning`), cache lokal (`data/processed/*.csv`), dan Bot Telegram Satgas Pangan.

```mermaid
flowchart TD
    subgraph SCHEDULER["Trigger Layer (Windows Task Scheduler / Manual Batch)"]
        TASK["setup_task_scheduler.ps1 → update_catchup_task.cmd (07:00 / Logon)"]
        BAT["run_pipeline.bat → scripts/run_daily_pipeline.py (Manual / Batch)"]
    end

    subgraph STAGE1["Stage 1: Ingestion & Enrichment Engine"]
        TASK -->|Catch-Up| CATCH["scripts/update_catchup.py"]
        BAT -->|Daily Scrape| HARIAN["scripts/update_harian.py"]
        CATCH -->|RobustFetcher| SISKA["SISKAPERBAPO Jatim (6 Pasar)"]
        HARIAN -->|RobustFetcher| SISKA
        SISKA -->|Forward-Fill Imputation| SUPA_SILVER[("Supabase: fact_harga_pasar & fact_harga_produsen")]
    end

    subgraph STAGE2["Stage 2: Inference & EWS Scoring"]
        TASK --> FC_STEP["scripts/run_forecasting.py --horizon 14 --from-db --all-commodities"]
        BAT --> FC_STEP
        REGISTRY["models/forecasting/registry.json"] -->|Integrity SHA-256| FC_STEP
        SUPA_SILVER -->|Lag & Lead Features| FC_STEP
        FC_STEP -->|p10, p50, p90| SUPA_GOLD[("Supabase: fact_forecast")]
        FC_STEP -->|4-Pillar Composite Scores| SUPA_EWS[("Supabase: fact_early_warning")]
    end

    subgraph STAGE3["Stage 3: Evaluation & Alerting"]
        TASK --> TG_STEP["scripts/generate_daily_alerts.py"]
        BAT --> TG_STEP
        SUPA_EWS --> TG_STEP
        TG_STEP -->|Filter WASPADA / TINGGI| TELEGRAM["Telegram Bot Satgas Pangan"]
    end
```

---

## Interface

### Master & Operational CLI Scripts

- `run_daily_pipeline.py`: Master Pipeline Runner harian mengorkestrasi penarikan data, peramalan multi-step, kalkulasi risiko EWS, hingga penyiaran alert Telegram.
  - `--tanggal <YYYY-MM-DD>` *(opsional)*: Menentukan tanggal target scraping manual (default: kemarin WIB).
  - `--skip-scrape` *(flag)*: Melewati tahap scraping data pasar/produsen.
  - `--skip-forecast` *(flag)*: Melewati tahap peramalan dan penilaian risiko EWS.
  - `--local-only` *(flag)*: Menyimpan hasil prediksi dan EWS hanya ke file CSV lokal tanpa upsert ke Supabase.
  - `--horizon <int>` *(default: 14)*: Panjang horizon peramalan dalam hari.
  - *Exit Codes*: `0` (sukses), `1` (kegagalan fatal scraping), `2` (kegagalan inferensi/EWS).

- `update_harian.py`: Ingesti single-date ke Supabase dengan validasi anomali dan forward-fill imputation.
  - `--tanggal <YYYY-MM-DD>` *(opsional)*: Tanggal target (default: kemarin WIB).
  - *Exit Codes*: `0` (sukses atau hari libur resmi pasar tutup), `1` (kegagalan scraping/koneksi).

- `update_catchup.py`: Deteksi gap historis dan backfill multivariat (pasar, produsen, cuaca, inflasi).
  - `--maks <int>` *(default: 40)*: Batas maksimum tanggal bolong yang diproses dalam 1 sesi.
  - `--mulai <YYYY-MM-DD>` *(opsional)*: Titik awal pemaksaan pencarian tanggal bolong.

- `run_forecasting.py`: Mesin inferensi produksi untuk peramalan harga pangan 14 hari ke depan dan kalkulasi 4 pilar risiko EWS.
  - `--horizon <int>` *(default: 14)*: Horizon ramalan ($H=1..14$).
  - `--all-commodities` *(flag)*: Jalankan inferensi untuk seluruh 37 komoditas (tanpa flag hanya 7 komoditas prioritas).
  - `--use-weather` *(flag)*: Memaksa pengaktifan fitur cuaca (nonaktif secara default).
  - `--from-db` *(flag)*: Menarik data input langsung dari Supabase PostgreSQL (dengan fallback otomatis ke CSV lokal).
  - `--local-only` *(flag)*: Tidak melakukan upsert ke Supabase, hanya menyimpan output ke `data/processed/fact_forecast.csv` dan `data/processed/fact_early_warning.csv`.

- `generate_daily_alerts.py`: Evaluasi skor risiko gabungan dari `data/processed/fact_early_warning.csv` dan menyiarkan notifikasi ke grup Satgas Pangan Telegram.

- `run_unified_retraining.py`: Harness retraining & benchmarking terpadu untuk seluruh 37 komoditas pangan aktif (*Parsimony Rule* $\ge 3\%$ WAPE relatif).

- `update_registry_hashes.py`: Utilitas CLI untuk menghitung ulang digest SHA-256 model `.pkl` ke `models/forecasting/registry.json`.

- `experiments/run_apple_to_apple_experiment.py`: Skrip eksperimen ad-hoc perbandingan 6 arsitektur *multi-step forecasting* pada komoditas 39 dan 50.

### Windows Automation Scripts
- `setup_task_scheduler.ps1`: Skrip registrasi otomatis Windows Task Scheduler untuk tugas harian.
- `run_background.vbs`: VBScript silent headless runner untuk background catch-up execution.
- `update_catchup_task.cmd`: Wrapper batch catch-up dengan rotasi log otomatis 14 hari.

---

## Invariants

- **On-Premise Scraping Mandatory (Cloudflare WAF Block):** Server SISKAPERBAPO memblokir IP datacenter publik (HTTP 403 Forbidden). Scraping harian wajib dijalankan On-Premise via Windows Task Scheduler. DILARANG memindahkan skrip scraping ke GitHub Actions.
- **Zero Lookahead Bias:** Dilarang menggunakan backward-fill (`bfill`), centered rolling windows, atau interpolasi linier pada data harga. Imputasi `ffill` dibatasi ketat maksimum 7 hari (`ffill(limit=7)`). Seluruh fitur rolling window wajib di-shift mundur (`.shift(1)`).
- **Wholesale Transmission Features:** Komoditas volatil wajib mengikutsertakan fitur lag transmisi harga Pasar Induk Keputran (`keputran_price_lag_1`, `lag_2`, `lag_3`).
- **EWS Plateau Amnesia Prevention:** Pada kondisi krisis berkepanjangan dengan harga tertahan tinggi, rasio standar deviasi $std_{7d}/std_{30d}$ bisa mengecil; sistem menerapkan Z-score override ($Z \ge 2.0$) agar pilar volatilitas tetap mempertahankan 20 poin risiko penuh.
- **Model Deserialization Integrity:** Pemuatan model `.pkl` wajib memverifikasi path traversal containment (`resolved_path.startswith(base_resolved)`) dan validasi SHA-256 digest terhadap `registry.json`.
- **Database Connection Pooler Fallback:** Ingestion dan inferensi memprioritaskan port 6543 (*Transaction Pooler*) dan beralih otomatis ke port 5432 (*Session Pooler*) bila terjadi timeout.

---

## Side Effects

- **Remote Database Mutations:** Melakukan insert/upsert idempotent ke tabel Supabase PostgreSQL (`fact_harga_pasar`, `fact_harga_produsen`, `fact_cuaca`, `fact_forecast`, `fact_early_warning`).
- **External Network Scraping:** Menembus web SISKAPERBAPO Jatim, Open-Meteo ERA5 API, dan BPS Jatim.
- **Telegram Notification Broadcast:** Mengirim pesan krisis pangan ke Satgas Pangan via Telegram Bot API. Token bot dimasker otomatis (`[REDACTED_BOT_TOKEN]`).
- **Local Filesystem Disk Writes:** Menulis log rotasi di `logs/` dan output cache di `data/processed/`.

---

## Verification

```bash
# 1. Jalankan unit dan integrasi test lengkap (112 tests collected)
pytest tests/ -v

# 2. Jalankan test terarah modul peramalan dan EWS
pytest tests/test_forecast_engine.py -v
pytest tests/test_ews_adaptive.py -v
pytest tests/test_anomaly_detector.py -v

# 3. Smoke test inferensi peramalan lokal (dry-run tanpa database mutation)
python scripts/run_forecasting.py --horizon 14 --local-only

# 4. Smoke test pipeline eksekusi harian
python scripts/run_daily_pipeline.py
```
