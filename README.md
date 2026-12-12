# APK FILM — Game Web Tebak Film dari Potongan Adegan

**APK FILM** adalah aplikasi web kuis tebak judul film dari potongan adegan (terinspirasi dari *Framed.wtf*). Proyek ini menggabungkan 3 dataset Kaggle yang dipra-proses di Kaggle Notebook menjadi JSON ringan sehingga backend cukup berjalan dengan **FastAPI + Uvicorn** tanpa dependensi ML di runtime.

---

## Fitur Utama

1. **Daily Challenge (`daily`)**
   - 1 film deterministik yang sama untuk seluruh pemain setiap hari (berbasis hash tanggal), lengkap dengan kartu skor untuk dibagikan.
2. **Duel 5 Film / Shareable Gauntlet (`gauntlet`)**
   - Menghasilkan tautan tantangan (`/?gauntlet=KODE`) berisi 5 film identik untuk adu skor dengan teman tanpa login.
3. **Mode Bebas (`endless`)**
   - Permainan tanpa batas dengan pemilihan film acak dan pelacakan sesi agar soal tidak berulang.
4. **Radar Panas-Dingin (Proximity Feedback)**
   - Setiap tebakan salah dibandingkan dengan jawaban asli menggunakan `movie_lookup.json` berdasarkan **tahun rilis** (sama / lebih baru / lebih lama) dan **genre** (cocok / mirip / berbeda).
5. **Urutan Adegan Director's Cut & Anti-Spoiler**
   - Gambar adegan diurutkan dari tipe *shot* lebar/sulit ke *close-up*/jelas berdasarkan kolom `tag` dari *Film Shots Dataset*.
   - Nama file gambar disamarkan (`s_00001.jpg`, `m_0001.png`) dan seluruh validasi jawaban berjalan di server agar kunci jawaban tidak muncul di *Inspect Element*.
6. **Ronde Bonus: Misteri Ekspresi (`mystery`)**
   - Memanfaatkan 176 file PNG tanpa label dari dataset *scene movie face expression*. Pemain menebak judul film lewat autocomplete dan suara disimpan di `data/community_labels.json` dengan ambang konsensus minimal 3 suara sama.

---

## Struktur Direktori

```text
apk-film/
├── README.md                    # Dokumentasi proyek & panduan menjalankan
├── .gitignore                   # Daftar file yang diabaikan Git
├── Dockerfile                   # Konfigurasi container untuk Render / HF Spaces / Railway
├── render.yaml                  # Konfigurasi deployment untuk Render
├── backend/
│   ├── main.py                  # Server FastAPI (API game, autocomplete, anti-spoiler, static files)
│   └── requirements.txt         # Dependensi Python (fastapi, uvicorn)
├── frontend/
│   ├── index.html               # Antarmuka utama 4 mode permainan
│   ├── style.css                # Tampilan responsif tema gelap
│   └── app.js                   # Logika game, autocomplete, Radar Panas-Dingin, Gauntlet, & Misteri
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

## Sumber Dataset (Kaggle)

Proyek ini menggabungkan 3 dataset Kaggle melalui [`scripts/kaggle_prepare_data.py`](./scripts/kaggle_prepare_data.py):

| Dataset Kaggle | Peran di Proyek | Catatan Teknis |
| :--- | :--- | :--- |
| [`jmitchel3/film-shots-dataset`](https://www.kaggle.com/datasets/jmitchel3/film-shots-dataset) | **Bank Soal Utama** (3.640 potongan adegan dari *shot.cafe*) | Judul dan tahun diekstrak dari kolom `path`; kolom `tag` dipakai untuk urutan *Director's Cut*. |
| [`rounakbanik/the-movies-dataset`](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset) | **Pengaya Metadata, Autocomplete, & Panas-Dingin** (45.466 film) | Digabungkan dengan *Left Join*. Data TMDB mencakup film hingga Juli 2017, sehingga film pasca-2017 tetap tampil dengan fallback aman. |
| [`ceofaila/scene-movie-face-expression`](https://www.kaggle.com/datasets/ceofaila/scene-movie-face-expression) | **Ronde Bonus: Misteri Ekspresi** (176 file PNG tanpa label) | Dilabeli bertahap lewat fitur voting komunitas. |

---

## Cara Menjalankan di Lokal

### 1. Siapkan Data Game
Jalankan [`scripts/kaggle_prepare_data.py`](./scripts/kaggle_prepare_data.py) di Kaggle Notebook dengan 3 dataset di atas terpasang sebagai *Input*, lalu unduh `apk_film_game_data.zip` dan ekstrak isinya ke folder `data/`.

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

### 3. Jalankan Server

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

**macOS / Linux:**
```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Buka browser di `http://127.0.0.1:8000`.

---

## Daftar Endpoint API

| Method | Endpoint | Fungsi |
| :--- | :--- | :--- |
| `GET` | `/` | Menyajikan antarmuka utama `frontend/index.html` |
| `GET` | `/api/health` | Status server, tanggal hari ini, total film, judul, dan gambar misteri |
| `GET` | `/api/titles?q=...&limit=10` | Pencarian autocomplete judul film di sisi server |
| `POST` | `/api/round/start` | Memulai sesi ronde baru (`mode`: `daily`, `gauntlet`, atau `endless`) |
| `POST` | `/api/round/{round_id}/guess` | Validasi tebakan/lewati, buka petunjuk bertahap, dan hitung Radar Panas-Dingin |
| `GET` | `/api/mystery/next?exclude=...` | Mengambil gambar acak untuk Ronde Bonus Misteri Ekspresi |
| `POST` | `/api/mystery/{mystery_id}/vote` | Mencatat suara komunitas untuk judul film gambar misteri |

---

## Deployment

Proyek dilengkapi `Dockerfile` dan `render.yaml` sehingga backend, frontend, dan aset gambar dapat dideploy sebagai satu layanan:

- **Hugging Face Spaces (Docker):** Port default `7860` sudah dikonfigurasi di `Dockerfile`.
- **Render (Web Service - Docker):** Hubungkan repositori GitHub ke Render agar `render.yaml` terbaca otomatis.
- **Railway:** Mendukung langsung `Dockerfile` dengan variabel lingkungan `${PORT}`.

> **Catatan Penyimpanan:** Pada tier gratis Render/HF Spaces, `data/community_labels.json` bersifat *ephemeral* (ter-reset saat container restart). Untuk penggunaan publik jangka panjang, penyimpanan voting perlu dipindahkan ke database eksternal atau persistent volume.
