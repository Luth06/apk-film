# Folder `data/` — Aset Game APK FILM

Ekstrak file `apk_film_game_data.zip` yang dihasilkan dari `scripts/kaggle_prepare_data.py` ke dalam folder ini hingga strukturnya menjadi:

```text
data/
├── quiz_bank.json
├── autocomplete_titles.json
├── movie_lookup.json
├── mystery_bank.json
├── community_labels.json   # Dibuat otomatis saat ada voting di Ronde Bonus
├── scenes/
│   ├── s_00001.jpg
│   └── ...
└── mystery_scenes/
    ├── m_0001.png
    └── ...
```

**Catatan GitHub:**
- Jika total ukuran gambar di `data/scenes/` dan `data/mystery_scenes/` kecil (< 100 MB), Anda boleh langsung meng-commit folder ini agar deployment ke Render/Hugging Face Spaces otomatis jalan.
- Jika ukuran aset sangat besar, pertimbangkan menggunakan **Git LFS** atau mengurangi `MAX_MOVIES` di `scripts/kaggle_prepare_data.py`.
