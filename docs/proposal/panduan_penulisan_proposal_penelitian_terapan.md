# Panduan & Kerangka Proposal Penelitian Terapan — HargaWatch Surabaya

**Acuan Template:** `docs/proposal/template/template_proposal_Penelitian Terapan.docx` & `contoh_proposal.docx`  
**Acuan Sistem:** Codebase `hargawatch-surabaya` (`main`)

## Aturan Dasar Penulisan
1. **Patuhi Template:** Isi hanya pada kotak `[………]` yang tersedia; jangan ubah margin, *header/footer*, atau urutan bagian.
2. **Wajib Referensi per Metode:** Setiap metode, algoritma, skema validasi, maupun metrik evaluasi yang disebut **wajib** memiliki sitasi bernomor IEEE (`[1]`, `[2]`, ...) sesuai urutan kemunculan.
3. **Kedalaman Bahasa Proposal:** Tulis di level konseptual-aplikatif (setara `contoh_proposal.docx`). Hindari menyebut detail kode internal (nama fungsi, kolom DB, env flag, atau konfigurasi teknis tingkat rendah).
4. **Ketepatan Istilah:** Sistem bersifat **prediktif berbasis urutan waktu**, bukan *causal inference*. Gunakan istilah *berbasis urutan waktu (kronologis)* atau *bebas kebocoran data masa depan*, **bukan** *"kausal"*.
5. **Batas Kata:** Judul $\le 20$ kata | Ringkasan $\le 300$ kata | Kata Kunci = 5 (`;`) | Pendahuluan $\le 1500$ kata | Metode $\le 1000$ kata.

---

## A. JUDUL *(Maks. 20 Kata)*
* **Cara Tulis:** 1 kalimat lugas memuat metode inti (*Quantile Gradient Boosting* / komparasi GBDT & baseline), objek (*harga pangan & peringatan dini*), dan lokasi (*Kota Surabaya*).

## B. RINGKASAN *(Maks. 300 Kata)*
* **Cara Tulis:** 1 paragraf utuh (tanpa poin) mengikuti alur 4 lapis:
  1. **Urgensi:** Ketergantungan pasokan Kota Surabaya, gejolak harga pangan rentan, serta keterbatasan pemantauan reaktif dan model tunggal yang seragam.
  2. **Tujuan:** Mengembangkan dan memvalidasi sistem peramalan harga (GBDT vs baseline) dan *Early Warning System* (EWS) adaptif 4 pilar untuk 37 komoditas di 6 pasar Kota Surabaya.
  3. **Metode:** Akuisisi data historis SISKAPERBAPO (2020–2026), prapemrosesan kronologis bebas kebocoran masa depan, fitur transmisi Pasar Induk Keputran & kalender, komparasi *Quantile GBDT* + *Monotone Rearrangement* vs baseline via *walk-forward validation*, skoring EWS 4 pilar, integrasi web, dan uji pengguna.
  4. **Luaran Target:** **(1) Dokumen Proposal & Laporan Akhir Penelitian Terapan**, **(2) Prototipe Sistem *HargaWatch Surabaya***, **(3) Video Demonstrasi & Diseminasi Sistem**, serta **(4) Hak Cipta (HKI) Perangkat Lunak** *(opsional)*.

## C. KATA KUNCI *(5 Frasa)*
* **Cara Tulis:** 5 istilah teknis dipisah titik koma (`;`), tanpa titik di akhir (mencakup domain harga pangan, *quantile gradient boosting*, *monotone rearrangement*, *walk-forward validation*, *early warning system*).

---

## D. PENDAHULUAN *(Maks. 1500 Kata)*
Gunakan 5 sub-judul tebal berurutan berikut:

1. **Latar Belakang** *(~350 kata)*
   * Surabaya sebagai konsumen netto bergantung pasokan sentra Jawa Timur.
   * Data SISKAPERBAPO mencakup **37 komoditas** di **6 pasar** (Tambahrejo, Wonokromo, Genteng, Pucang Anom, Pasar Induk Keputran, Soponyono) sejak 2020–2026 dengan variasi volatilitas dan kekosongan pelaporan di sebagian pasar/komoditas.
   * Pemantauan eksisting masih reaktif, sementara EWS sederhana rentan *"amnesia krisis"* (*plateau amnesia*) saat harga bertahan mahal.
2. **Rumusan Permasalahan** *(~180 kata)*
   * Risiko *overfitting* model tunggal akibat heterogenitas ekstrem 37 komoditas (stabil/ber-HET vs volatil).
   * Kebutuhan proyeksi interval risiko ($p_{10}, p_{50}, p_{90}$) yang bebas saling silang (*non-crossing*) dan teruji secara kronologis.
   * Belum terintegrasinya sinyal transmisi pasar induk, EWS anti-amnesia, dan portal informasi publik ringan di Surabaya.
3. **Pendekatan Pemecahan Masalah** *(~220 kata — poin ber-subjudul tebal + sitasi `[X]`)*
   * Akuisisi data harian & imputasi maju terbatas searah waktu (maks. 7 hari).
   * Ekstraksi fitur urutan waktu: lag harga lokal, statistik bergerak, lag transmisi Pasar Keputran, dan kalender musiman/hari raya.
   * Pemodelan *Quantile GBDT* + *Monotone Rearrangement* yang dievaluasi terhadap baseline dengan prinsip *parsimony*.
   * EWS adaptif 4 pilar (tren, volatilitas + *z-score* anti-amnesia, disparitas antar-pasar, proyeksi kuantil) & portal web interaktif.
4. **State-of-The-Art dan Kebaruan** *(~400 kata)*
   * **State of the Art:** Sintesis singkat literatur EWS pangan, debat baseline sederhana vs ML (*M5 Competition*), GBDT kuantil + *Monotone Rearrangement*, dan riset harga pangan Indonesia (2022–2025).
   * **Kebaruan Penelitian** *(fokus kontribusi sistem, tanpa bahasa komparasi)*:
     1. Kerangka peramalan dua jalur (*Two-Tier Parsimony*) dengan jaminan pita kuantil monotonik ($p_{10} \le p_{50} \le p_{90}$).
     2. Pemanfaatan sinyal jeda waktu transmisi harga Pasar Induk Keputran ke pasar eceran Surabaya.
     3. EWS adaptif 4 pilar dengan mekanisme *anti-amnesia plateau* dan evaluasi risiko ekor (*tail-risk*).
     4. Integrasi prototipe *end-to-end* dari akuisisi otomatis hingga portal layanan publik Kota Surabaya.
5. **Peta Jalan (*Road Map*) 5 Tahun** *(~120 kata + `Gambar 1`, fokus Pemerintah Kota Surabaya)*
   * **2024–2025:** Pengumpulan data 6 pasar $\times$ 37 komoditas, analisis eksplorasi pola data, purwarupa awal.
   * **2026 (Usulan):** Pemodelan GBDT vs baseline multi-horizon, kalibrasi EWS, uji lapangan bersama pemangku kepentingan di Surabaya.
   * **2027–2028:** Pengumpulan data pendukung (volume pasokan Keputran & cuaca sentra pemasok) untuk meningkatkan performa model **komoditas volatil**.
   * **2029–2030:** Hilirisasi operasional penuh sebagai sistem pendukung keputusan TPID / Pemerintah Kota Surabaya.

---

## E. METODE *(Maks. 1000 Kata — tidak perlu tulis hasil akhir eksperimen)*
1. **Alur Penelitian (`Gambar 2. Diagram Alir Penelitian`):** Bedakan visual & uraian antara tahap **Sudah Dilaksanakan** (akuisisi data 2020–2026, analisis eksplorasi, purwarupa web) vs **Akan Dikerjakan** (rekayasa fitur, eksperimen GBDT vs baseline, kalibrasi EWS, *user testing* di Surabaya, pembuatan video, serta HKI *(opsional)*).
2. **Variabel Penelitian:**
   * *Independen ($X$):* Fitur berbasis urutan waktu sebelum titik asal $t$ (lag harga lokal, statistik bergerak, laju perubahan, lag Pasar Keputran, indikator kalender target, identitas pasar).
   * *Dependen ($Y$):* Harga eceran horizon $t+h$, kuantil $(p_{10}, p_{50}, p_{90})$, serta skor (0–100) & status EWS (*Normal, Waspada, Tinggi*).
3. **Pemodelan, Splitting/Validasi, & Metrik Evaluasi** *(sertakan sitasi `[X]` di tiap item)*:
   * **Model:** Komparasi **Baseline** (*Naive Persistence*, *7-Day SMA*) vs kandidat **GBDT** (*XGBoost, CatBoost, LightGBM*) dengan *Quantile/Pinball Loss* ($\alpha \in \{0{,}10, 0{,}50, 0{,}90\}$) dan *Monotone Rearrangement*.
   * **Splitting & Validasi:** Tanpa *random split*; gunakan ***Rolling-Origin Walk-Forward Validation*** secara kronologis untuk horizon $H+1\dots H+14$.
   * **Metrik Peramalan:** **WAPE**, **MAE** (Rp), **PICP** (80% CI), dan **Directional Accuracy** (termasuk evaluasi arah pada pergerakan harga riil).
4. **Metode Composite Scoring EWS 4-Pilar & Arsitektur Sistem (`Gambar 3`, `Gambar 4`):**
   * **Skor Komposit EWS (0–100 Poin):** Hitung harian per pasangan (pasar, komoditas) dari 4 pilar berbobot `[X]`:
     1. *Pilar 1 — Tren Harga (0–20):* Laju perubahan harga 7 hari terakhir dengan ambang adaptif per kelompok volatilitas komoditas (volatil, moderat, pokok/HET).
     2. *Pilar 2 — Volatilitas & Anti-Amnesia Plateau (0–20):* Pemicu ganda (*dual-trigger*) nilai maksimum antara rasio volatilitas ($\sigma_{7d}/\sigma_{30d}$) dan *z-score* tingkat harga 30 hari agar alarm tetap menyala saat harga bertahan tinggi.
     3. *Pilar 3 — Disparitas Spasial Pasar (0–20):* Penipisan margin grosir–eceran terhadap Pasar Induk Keputran (komoditas hortikultura) atau sebaran harga antar-6 pasar (komoditas non-Keputran).
     4. *Pilar 4 — Proyeksi Risiko Masa Depan (0–40):* Gabungan kenaikan median proyeksi $H+7$ (0–20) dan risiko ekor (*tail-risk*) bila batas atas kuantil $p_{90}$ melampaui rekor tertinggi 90 hari (0–20).
   * **Klasifikasi & Evaluasi EWS:** Kategori *Normal* ($<40$), *Waspada* ($40\text{–}69$), dan *Tinggi* ($\ge 70$) (mengecualikan entitas tanpa transaksi $>7$ hari), dievaluasi dengan **Crisis Recall**, **Precision**, **False Alarm Rate**, dan **Lead Time** `[X]`.
   * **Arsitektur Sistem:** Ringkas 4 lapis (*Akuisisi Data $\rightarrow$ Basis Data Cloud $\rightarrow$ Mesin Analitik & EWS $\rightarrow$ Portal Web & Notifikasi*).
5. **Indikator Capaian (`Tabel 1`) & Tim (`Tabel 2`):**
   * `Tabel 1`: `No | Tahapan Kegiatan | Indikator Capaian | Target`.
   * `Tabel 2`: `Peran/Nama | Keahlian | Tahapan & Tanggung Jawab` (selaraskan juga aktivitas berbiaya dengan **RAB**: hosting, survei/FGD Surabaya, video demonstrasi, serta HKI *(opsional bila diajukan)*).

---

## F. HASIL YANG DIHARAPKAN
1 paragraf dampak praktis bagi warga, UMKM, dan Pemkot Surabaya + daftar luaran (konsisten dengan Ringkasan & Tabel 1):
1. **Dokumen Proposal & Laporan Akhir Penelitian Terapan**
2. **Prototipe Sistem Tervalidasi *HargaWatch Surabaya***
3. **Video Demonstrasi dan Diseminasi Sistem *HargaWatch Surabaya***
4. **Pendaftaran Hak Cipta (HKI) Perangkat Lunak** *(opsional)*

---

## G. JADWAL PENELITIAN
* **Instruksi:** Kosongkan draf kegiatan di sini; susun langsung menggunakan **tabel matriks bawaan template** (`No | Nama Kegiatan | Bulan 1..12` dengan `√`) atau **Gantt Chart** (JPG/PNG) yang urutannya identik dengan tahapan pada **Bagian E**.

---

## H. DAFTAR PUSTAKA *(Pemetaan Referensi Wajib per Metode)*
Gunakan sistem nomor IEEE urut kemunculan. Lengkapi detail jurnal & DOI asli untuk setiap metode yang dipakai:
* **Baseline & *Parsimony*:** Makridakis et al. (2022, *Int. J. Forecasting*); Elsayed et al. (2021).
* **XGBoost & *Quantile Loss*:** Chen & Guestrin (2016, *ACM KDD*); Koenker & Bassett (1978, *Econometrica*).
* **CatBoost / LightGBM:** Prokhorenkova et al. (2018, *NeurIPS*); Ke et al. (2017, *NeurIPS*).
* **Monotone Rearrangement:** Chernozhukov et al. (2010, *Econometrica*).
* **Walk-Forward Validation & Metrik (WAPE/MAE/PICP/DA):** Tashman (2000, *Int. J. Forecasting*); Hyndman & Athanasopoulos; Hyndman & Koehler (2006); Khosravi et al. (2011).
* **EWS Pangan & Anomali Harga:** BI & Kemendag (2020); FAO *IFPA* (2021); Martins-Filho et al. (2018, *IFPRI*).
* **Pembanding State-of-the-Art (2022–2025):** 5–8 artikel jurnal terbaru tentang peramalan harga komoditas & EWS pangan Indonesia.

---

## I. Checklist Gambar & Tabel Wajib
* `Gambar 1. Peta Jalan Penelitian (2024–2030)` *(PNG, dibuat rekan — fokus Pemkot Surabaya & data komoditas volatil 2027–2028)*.
* `Gambar 2. Diagram Alir Penelitian` *(PNG/JPG, dibuat rekan — bedakan Sudah Dilaksanakan vs Akan Dikerjakan)*.
* `Gambar 3. Arsitektur Sistem HargaWatch` *(dapat memakai/merapikan [arsitektur-sistem-hargawatch.png](../../brand/arsitektur-sistem-hargawatch.png))*.
* `Gambar 4. Skema Pemodelan (GBDT vs Baseline) & EWS 4-Pilar` *(PNG, dibuat rekan)*.
* `Tabel 1. Indikator Capaian` & `Tabel 2. Tanggung Jawab Tim/Mitra` *(di Bagian E)* + `Tabel Jadwal / Gantt Chart` *(di Bagian G)*.
