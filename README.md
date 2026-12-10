# 🎬 APK FILM — Game Tebak Film dari Potongan Adegan

**APK FILM** adalah aplikasi web game kuis tebak judul film berbasis potongan adegan (ala *Framed.wtf*) yang dilengkapi fitur **Autocomplete** (45.000+ judul film), **Radar Panas-Dingin** (perbandingan tahun rilis & genre), urutan adegan **Director's Cut**, **Daily Challenge**, **Duel 5 Film (Shareable Gauntlet)**, serta **Ronde Bonus: Misteri Ekspresi** berbasis *crowdsourcing* komunitas.

> **Catatan Penting untuk AI / Kolaborator Berikutnya:**
> Baca juga file [`AI_CONTEXT.md`](./AI_CONTEXT.md) sebelum memodifikasi kode. Proyek ini **sudah mengalami pivot** dari konsep awal (*Visual Search AI* pakai CLIP + FAISS) menjadi **Game Kuis Tebak Film** yang ringan tanpa dependensi AI/ML di runtime backend (`fastapi` + `uvicorn` saja).

---

## ✨ Fitur Utama (Iterasi 3 — Aktif)

1. **📅 Daily Challenge (`daily`)**
   - 1 film deterministik yang sama untuk seluruh pemain setiap hari (berbasis hash tanggal).
   - Mendukung salin **Kartu Skor Emoji** (`🟥🟥🟩⬜⬜`) untuk dibagikan.
2. **⚔️ Duel 5 Film / Shareable Gauntlet (`gauntlet`)**
   - Menghasilkan tautan tantangan unik (`/?gauntlet=KODE`) berisi 5 film identik untuk adu skor dengan teman **tanpa perlu login**.
3. **♾️ Mode Bebas (`endless`)**
   - Bermain tanpa batas dengan film acak dan pelacakan sesi agar soal tidak berulang.
4. **🌡️ Radar Panas-Dingin (Proximity Feedback)**
   - Setiap tebakan salah otomatis dibandingkan dengan jawaban asli menggunakan `movie_lookup.json`:
     - **Tahun Rilis:** 🎯 Sama / 🔼 Lebih Baru / 🔽 Lebih Lama
     - **Genre:** 🎯 Cocok / 🟨 Mirip / ❌ Beda
5. **🎥 Urutan Adegan *Director's Cut* & Anti-Spoiler**
   - Gambar adegan diurutkan otomatis dari tipe *shot* lebar/sulit ke *close-up*/jelas berdasarkan kolom `tag` dari *Film Shots Dataset*.
   - Nama file gambar disamarkan (`s_00001.jpg`, `m_0001.png`) dan validasi jawaban dilakukan sepenuhnya di server agar tidak bisa diintip melalui *Inspect Element*.
6. **🕵️ Ronde Bonus: Misteri Ekspresi (`mystery`)**
   - Memanfaatkan 176 file PNG tanpa label dari dataset *scene movie face expression*.
   - Pemain menebak judul film melalui autocomplete; suara disimpan di `data/community_labels.json` dengan ambang batas konsensus minimal **3 suara sama**.

---

## 🗂️ Struktur Direktori

```text
apk-film/
├── README.md                    # Dokumentasi utama & panduan jalankan proyek
├── AI_CONTEXT.md                # Ringkasan arsitektur & konteks khusus untuk AI berikutnya
├── .gitignore                   # Daftar file yang diabaikan Git
├── Dockerfile                   # Konfigurasi container untuk Hugging Face Spaces / Render / Railway
├── render.yaml                  # Konfigurasi deployment otomatis untuk Render
├── backend/
│   ├── main.py                  # Server FastAPI (API game, autocomplete, anti-spoiler, static files)
│   └── requirements.txt         # Dependensi Python ringan (fastapi, uvicorn)
├── frontend/
│   ├── index.html               # Halaman utama 4 mode permainan
│   ├── style.css                # Tema gelap sinematik responsif
│   └── app.js                   # Logika game, autocomplete, Panas-Dingin, Gauntlet, & Bonus Misteri
├── scripts/
│   └── kaggle_prepare_data.py   # Skrip Kaggle Notebook untuk mengolah 3 dataset menjadi data game
└── data/
    ├── README.md                # Panduan mengekstrak hasil olahan Kaggle ke folder ini
    ├── quiz_bank.json           # (Generated di Kaggle) Bank soal film + urutan adegan
    ├── autocomplete_titles.json # (Generated di Kaggle) Daftar 45.000+ judul film untuk autocomplete
    ├── movie_lookup.json        # (Generated di Kaggle) Kamus tahun & genre untuk Radar Panas-Dingin
    ├── mystery_bank.json        # (Generated di Kaggle) Daftar 176 gambar Ronde Bonus
    ├── community_labels.json    # (Runtime) Penyimpanan suara komunitas Ronde Bonus
    ├── scenes/                  # (Generated di Kaggle) Gambar adegan disamarkan (s_00001.jpg, ...)
    └── mystery_scenes/          # (Generated di Kaggle) Gambar ekspresi wajah (m_0001.png, ...)
```

---

## 📊 Sumber Dataset (Kaggle)

Proyek ini menggabungkan 3 dataset Kaggle yang diproses melalui [`scripts/kaggle_prepare_data.py`](./scripts/kaggle_prepare_data.py):

| Dataset Kaggle | Peran di Proyek | Catatan Teknis |
| :--- | :--- | :--- |
| [`jmitchel3/film-shots-dataset`](https://www.kaggle.com/datasets/jmitchel3/film-shots-dataset) | **Bank Soal Utama** (3.640 potongan adegan dari *shot.cafe*) | Judul & tahun diekstrak dari kolom `path`; kolom `tag` dipakai untuk urutan *Director's Cut*. |
| [`rounakbanik/the-movies-dataset`](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset) | **Pengaya Metadata, Autocomplete, & Panas-Dingin** (45.466 film) | Digabungkan dengan *Left Join*. Data TMDB mencakup film hingga Juli 2017, sehingga film pasca-2017 tetap tampil dengan fallback aman. |
| [`ceofaila/scene-movie-face-expression`](https://www.kaggle.com/datasets/ceofaila/scene-movie-face-expression) | **Ronde Bonus: Misteri Ekspresi** (176 file PNG tanpa label) | Dilabeli secara bertahap lewat fitur voting komunitas. |

---

## 🚀 Cara Menjalankan di Lokal

### 1. Siapkan Data Game
Jalankan [`scripts/kaggle_prepare_data.py`](./scripts/kaggle_prepare_data.py) di **Kaggle Notebook** dengan 3 dataset di atas terpasang sebagai *Input*, lalu unduh `apk_film_game_data.zip` dan ekstrak seluruh isinya ke dalam folder `data/`.

### 2. Buat Virtual Environment & Instal Dependensi
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

### 3. Jalankan Server (Backend + Frontend dalam 1 Perintah)
**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

**macOS / Linux:**
```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Buka browser di **`http://127.0.0.1:8000`**.

---

## 🔌 Daftar Endpoint API

| Method | Endpoint | Fungsi |
| :--- | :--- | :--- |
| `GET` | `/` | Menyajikan antarmuka utama `frontend/index.html` |
| `GET` | `/api/health` | Status server, tanggal hari ini, total film, judul, & gambar misteri |
| `GET` | `/api/titles?q=...&limit=10` | Pencarian autocomplete judul film di sisi server |
| `POST` | `/api/round/start` | Memulai sesi ronde baru (`mode`: `daily`, `gauntlet`, atau `endless`) |
| `POST` | `/api/round/{round_id}/guess` | Validasi tebakan/lewati, buka hint bertahap, & hitung Radar Panas-Dingin |
| `GET` | `/api/mystery/next?exclude=...` | Mengambil gambar acak untuk Ronde Bonus Misteri Ekspresi |
| `POST` | `/api/mystery/{mystery_id}/vote` | Mencatat suara komunitas untuk judul film gambar misteri |

---

## ☁️ Deployment

Proyek sudah dilengkapi `Dockerfile` dan `render.yaml` sehingga backend, frontend, dan aset gambar dapat di-deploy sebagai **satu layanan**:

- **Hugging Face Spaces (Docker):** Cocok jika ukuran folder `data/scenes/` besar. Port default `7860` sudah dikonfigurasi di `Dockerfile`.
- **Render (Web Service - Docker):** Hubungkan repositori GitHub ini ke Render; file `render.yaml` akan otomatis terbaca.
- **Railway:** Mendukung langsung `Dockerfile` dengan variabel lingkungan `${PORT}`.

> **Catatan Penyimpanan:** Pada tier gratis Render/HF Spaces, file `data/community_labels.json` bersifat *ephemeral* (ter-reset saat container restart). Untuk skala publik, pindahkan penyimpanan voting ke database eksternal (misal Supabase/Turso/SQLite persistent volume).

---

## 🗺️ Roadmap & Rencana Pengembangan Berikutnya

- [ ] **Redesign Frontend ("Meja Detektif Sinema"):** Mengadopsi desain UI baru berbasis tema *Meja Detektif Sinema* (halaman Utama, Duel 5 Film, Mode Bebas & Bonus Misteri, Statistik & Lencana, serta tampilan responsif Ponsel) sambil mempertahankan kontrak API FastAPI yang sudah berjalan.
- [ ] **Halaman Statistik & Lencana:** Menyimpan riwayat permainan harian, distribusi tebakan, dan lencana pencapaian di `localStorage`.
- [ ] **Radar Panas-Dingin Hibrida (Opsional Lanjutan):** Menambahkan kemiripan *vibe* visual berbasis pra-komputasi vektor CLIP di Kaggle agar film pasca-2017 tetap memiliki skor kemiripan visual tanpa membebani server lokal.
- [ ] **Smart Progressive Reveal (Opsional Lanjutan):** Palet warna dominan & *smart crop* untuk film yang hanya memiliki 1–2 gambar adegan.
