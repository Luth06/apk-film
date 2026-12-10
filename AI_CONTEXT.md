# 🤖 AI_CONTEXT.md — Panduan Konteks untuk AI Berikutnya

File ini dibuat khusus agar model AI atau developer baru yang membuka repositori **APK FILM** langsung memahami konteks lengkap, keputusan arsitektur, struktur data, dan arah pengembangan selanjutnya tanpa perlu membaca ulang riwayat percakapan lama.

---

## 1. Ringkasan Proyek & Sejarah Pivot (WAJIB BACA)

- **Nama Proyek:** `APK FILM`
- **Konsep Awal (SUDAH DITINGGALKAN):** Website *Visual Search* di mana pengguna mengunggah foto adegan lalu AI (CLIP `clip-ViT-B-32` + FAISS) menebak judul filmnya.
- **Konsep Aktif Saat Ini:** **Game Kuis Tebak Film** (seperti *Framed.wtf*), di mana **website menampilkan potongan adegan film** dan **pengguna menebak judul filmnya** melalui input teks dengan *autocomplete*.
- **Implikasi Teknis:** Jangan menambahkan `torch`, `sentence-transformers`, `faiss-cpu`, atau `pillow` ke `backend/requirements.txt` kecuali user secara eksplisit meminta fitur lanjutan seperti *CLIP Visual Vibe* atau pemrosesan gambar di runtime. Saat ini backend sengaja dibuat ultra-ringan (`fastapi` + `uvicorn`).

---

## 2. Status Pengembangan Saat Ini

- **Dataset Pipeline (`scripts/kaggle_prepare_data.py`):** Sudah selesai untuk Iterasi 3 (menghasilkan `apk_film_game_data.zip` berisi `quiz_bank.json`, `autocomplete_titles.json`, `movie_lookup.json`, `mystery_bank.json`, `scenes/`, dan `mystery_scenes/`).
- **Backend (`backend/main.py`):** Sudah lengkap dan berfungsi lokal untuk 4 mode:
  1. `daily` (Daily Challenge deterministik per tanggal + kartu emoji)
  2. `gauntlet` (Duel 5 Film dengan kode seed di URL `/?gauntlet=KODE`)
  3. `endless` (Mode Bebas tanpa pengulangan dalam sesi)
  4. `mystery` (Ronde Bonus pelabelan 176 PNG dari *scene-movie-face-expression*)
- **Frontend (`frontend/`):** Versi fungsional gelap/sinematik sudah berjalan dan terhubung ke semua endpoint API.
- **Tahap Berikutnya yang Sedang Disiapkan User:**
  1. **Push proyek ke GitHub** dan (opsional) deploy ke Render / Hugging Face Spaces / Railway.
  2. **Redesign Frontend** mengikuti desain Stitch bertema **"Meja Detektif Sinema"** yang direncanakan mencakup tampilan:
     - Meja Detektif Sinema (utama / desktop)
     - Duel 5 Film
     - Mode Bebas & Bonus Misteri
     - Statistik & Lencana (disimpan di `localStorage`)
     - Meja Detektif Ponsel (mobile-responsive)

---

## 3. Skema Data di Folder `data/`

Folder `data/` diisi dengan mengekstrak `apk_film_game_data.zip` hasil eksekusi Kaggle Notebook:

### `data/quiz_bank.json`
```json
[
  {
    "id": 1,
    "title": "Midsommar",
    "year": 2019,
    "genres": "Horror, Drama, Mystery",
    "rating": 7.1,
    "overview": "Sinopsis film...",
    "poster_path": "/7LEI8ulZzO5gy9Ww2NVCrKmHeDZ.jpg",
    "scenes": ["s_00001.jpg", "s_00002.jpg"],
    "scene_tags": ["wide shot", "clean single"]
  }
]
```
- `scenes` sudah disamarkan namanya (`s_00001.jpg`) untuk mencegah spoiler.
- `scenes` dan `scene_tags` sudah diurutkan dari sulit/lebar (rank 1) ke jelas/wajah (rank 4) (*Director's Cut*).

### `data/autocomplete_titles.json`
Array string terurut berisi gabungan judul dari `quiz_bank.json` + 45.000+ judul dari *The Movies Dataset*:
```json
["10 Things I Hate About You", "12 Angry Men", "Midsommar", "..."]
```

### `data/movie_lookup.json`
Dictionary ternormalisasi (`normalize_title(title)`) untuk fitur **Radar Panas-Dingin**:
```json
{
  "inception": { "y": 2010, "g": ["Action", "Science Fiction", "Adventure"] },
  "midsommar": { "y": 2019, "g": ["Horror", "Drama", "Mystery"] }
}
```

### `data/mystery_bank.json`
Daftar 176 file PNG tanpa label dari dataset `ceofaila/scene-movie-face-expression`:
```json
[
  { "id": "m_0001", "file": "m_0001.png" }
]
```

### `data/community_labels.json` (dibuat otomatis saat runtime)
Menyimpan suara komunitas untuk Ronde Bonus (`CONSENSUS_THRESHOLD = 3`):
```json
{
  "m_0001": {
    "votes": {
      "the shining": { "display": "The Shining", "count": 3 }
    }
  }
}
```

---

## 4. Kontrak API & Aturan Penting

- **Anti-Spoiler:** Server **tidak pernah** mengirim judul jawaban (`answer`) dalam respons `/api/round/start` maupun `/api/round/{round_id}/guess` selama `status == "playing"`. Kunci jawaban hanya dikirim saat `status` berubah menjadi `"won"` atau `"lost"`.
- **Hint Bertahap (`build_hints` di `backend/main.py`):**
  - Salah ke-1: Tahun rilis (`year`)
  - Salah ke-2: Genre (`genres`)
  - Salah ke-3: Pola huruf judul (`pattern`, misal `T__ M_____`) + Rating TMDB (`rating`)
  - Salah ke-4: Sinopsis terpotong dengan judul film disensor (`[JUDUL DISENSOR]`)
- **Batas Metadata TMDB:** *The Movies Dataset* hanya mencakup film hingga Juli 2017. Banyak film di *Film Shots Dataset* rilis setelah 2017 (misal *Midsommar 2019*), sehingga `genres`, `rating`, `overview`, dan `poster_path` bisa kosong (`""` atau `null`). Frontend & backend wajib selalu menangani nilai kosong secara graceful.
- **Sesi Ronde In-Memory:** `state["active_rounds"]` disimpan di RAM (dibatasi 600 ronde terakhir). Aman untuk single-worker uvicorn (`uvicorn backend.main:app`), tetapi jika nanti memakai multiple workers perlu dipindah ke Redis/DB.

---

## 5. Instruksi untuk AI Saat Melanjutkan Proyek Ini

1. Selalu pertahankan kompatibilitas dengan kontrak endpoint `/api/*` di `backend/main.py` saat merombak UI frontend.
2. Jika user mengunggah file desain Stitch (`*.md` atau `code.html` untuk *Meja Detektif Sinema*), konversikan langsung ke `frontend/index.html`, `frontend/style.css`, dan `frontend/app.js` tanpa memutus alur 4 mode (`daily`, `gauntlet`, `endless`, `mystery`).
3. Jika user ingin memperluas bank soal atau menambah fitur pra-komputasi (seperti palet warna, smart crop, atau embedding CLIP offline), lakukan pra-komputasi di `scripts/kaggle_prepare_data.py` agar server FastAPI tetap ringan.
4. Untuk environment Windows PowerShell milik user, berikan perintah menggunakan `.\.venv\Scripts\python.exe -m uvicorn ...` agar tidak terkendala PowerShell execution policy.
