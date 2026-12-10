"""
APK FILM — Skrip Pra-Pemrosesan Dataset di Kaggle Notebook (Iterasi 3)
======================================================================
Pasang 3 dataset berikut sebagai Input di Kaggle Notebook:
1. jmitchel3/film-shots-dataset
2. rounakbanik/the-movies-dataset
3. ceofaila/scene-movie-face-expression

Output: /kaggle/working/apk_film_game_data.zip
Ekstrak isi ZIP ke folder `apk-film/data/` di proyek lokal Anda.
"""

import ast
import json
import os
import re
import shutil
import zipfile
import pandas as pd

# Konfigurasi path Kaggle Input
SHOTS_CSV = "/kaggle/input/datasets/jmitchel3/film-shots-dataset/dataset.csv"
MOVIES_CSV = "/kaggle/input/datasets/rounakbanik/the-movies-dataset/movies_metadata.csv"
MYSTERY_SRC = "/kaggle/input/datasets/ceofaila/scene-movie-face-expression"

# Fallback path standar Kaggle jika tidak di bawah subfolder /datasets/
if not os.path.exists(SHOTS_CSV):
    SHOTS_CSV = "/kaggle/input/film-shots-dataset/dataset.csv"
if not os.path.exists(MOVIES_CSV):
    MOVIES_CSV = "/kaggle/input/the-movies-dataset/movies_metadata.csv"
if not os.path.exists(MYSTERY_SRC):
    MYSTERY_SRC = "/kaggle/input/scene-movie-face-expression"

EXPORT_DIR = "/kaggle/working/game_assets"
ZIP_OUT_PATH = "/kaggle/working/apk_film_game_data.zip"

# Atur MAX_MOVIES = None untuk mengekspor seluruh film di dataset
MAX_MOVIES = 250


def normalize_text(text) -> str:
    if pd.isna(text):
        return ""
    cleaned = re.sub(r"[^a-z0-9\s]", "", str(text).lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def resolve_image_path(shots_root: str, rel_path: str):
    p1 = os.path.join(shots_root, str(rel_path))
    if os.path.exists(p1):
        return p1
    p2 = os.path.join(shots_root, str(rel_path).replace("dataset/", "", 1))
    if os.path.exists(p2):
        return p2
    return None


def parse_title_year(filepath: str):
    stem = os.path.splitext(os.path.basename(filepath))[0]
    match = re.match(r"^(.+?)-((?:19\d{2}|20[0-2]\d))(?:-|$)", stem)
    if match:
        raw_title = match.group(1).replace("-", " ").strip()
        year = int(match.group(2))
    else:
        raw_title = re.sub(r"-\d+$", "", stem).replace("-", " ").strip()
        year = None
    return pd.Series([raw_title.title(), year])


def extract_genres(genre_str) -> str:
    try:
        items = ast.literal_eval(genre_str)
        return ", ".join(g["name"] for g in items if isinstance(g, dict) and "name" in g)
    except Exception:
        return ""


def shot_difficulty_rank(tag) -> int:
    """Urutan Director's Cut: 1 (lebar/sulit) -> 4 (close-up/jelas)."""
    t = str(tag).lower() if pd.notna(tag) else ""
    if any(k in t for k in ["extreme wide", "wide", "long", "establishing", "aerial", "silhouette"]):
        return 1
    if any(k in t for k in ["group", "crowd", "two", "three", "medium", "over the shoulder", "ots"]):
        return 2
    if any(k in t for k in ["dirty", "insert", "profile"]):
        return 3
    if any(k in t for k in ["clean single", "single", "close"]):
        return 4
    return 2


def main():
    # 1. Baca & validasi Film Shots Dataset
    shots_root = os.path.dirname(SHOTS_CSV)
    df_shots = pd.read_csv(SHOTS_CSV)
    df_shots["full_path"] = df_shots["path"].apply(lambda p: resolve_image_path(shots_root, p))
    df_shots = df_shots.dropna(subset=["full_path"]).reset_index(drop=True)
    df_shots[["movie_title", "year"]] = df_shots["full_path"].apply(parse_title_year)
    df_shots["norm_title"] = df_shots["movie_title"].apply(normalize_text)

    # 2. Baca & bersihkan The Movies Dataset
    df_movies = pd.read_csv(MOVIES_CSV, low_memory=False)
    df_movies["norm_title"] = df_movies["title"].apply(normalize_text)
    df_movies["tmdb_year"] = pd.to_datetime(df_movies["release_date"], errors="coerce").dt.year
    df_movies["vote_count_num"] = pd.to_numeric(df_movies["vote_count"], errors="coerce").fillna(0)
    df_movies["vote_average_num"] = pd.to_numeric(df_movies["vote_average"], errors="coerce")
    df_movies["genres_clean"] = df_movies["genres"].apply(extract_genres)

    df_movies_sorted = df_movies.sort_values("vote_count_num", ascending=False)
    df_movies_by_ty = df_movies_sorted.drop_duplicates(subset=["norm_title", "tmdb_year"])
    df_movies_by_t = df_movies_sorted.drop_duplicates(subset=["norm_title"])

    meta_cols = [
        "overview",
        "genres_clean",
        "vote_average_num",
        "poster_path",
        "release_date",
        "imdb_id",
    ]

    # Left Join utama (judul + tahun)
    df_merged = df_shots.merge(
        df_movies_by_ty[["norm_title", "tmdb_year"] + meta_cols],
        left_on=["norm_title", "year"],
        right_on=["norm_title", "tmdb_year"],
        how="left",
    )

    # Fallback berdasarkan judul saja
    missing_mask = df_merged["overview"].isna()
    fallback_map = df_movies_by_t.set_index("norm_title")[meta_cols]
    for col in meta_cols:
        df_merged.loc[missing_mask, col] = df_merged.loc[missing_mask, "norm_title"].map(fallback_map[col])

    # 3. Ekspor aset game
    if os.path.exists(EXPORT_DIR):
        shutil.rmtree(EXPORT_DIR)

    img_out_dir = os.path.join(EXPORT_DIR, "scenes")
    mystery_out_dir = os.path.join(EXPORT_DIR, "mystery_scenes")
    os.makedirs(img_out_dir, exist_ok=True)
    os.makedirs(mystery_out_dir, exist_ok=True)

    df_export = df_merged.copy()
    df_export["diff_rank"] = df_export["tag"].apply(shot_difficulty_rank)
    df_export = df_export.sort_values(["movie_title", "year", "diff_rank"])

    quiz_movies = []
    scene_counter = 1

    grouped = df_export.groupby(["movie_title", "year"], dropna=False, sort=True)
    for movie_id, ((title, year), group) in enumerate(grouped, start=1):
        if MAX_MOVIES and movie_id > MAX_MOVIES:
            break

        scene_files = []
        scene_tags = []
        for _, row in group.head(5).iterrows():
            src_path = row["full_path"]
            ext = os.path.splitext(src_path)[1].lower() or ".jpg"
            safe_name = f"s_{scene_counter:05d}{ext}"
            shutil.copy2(src_path, os.path.join(img_out_dir, safe_name))
            scene_files.append(safe_name)
            scene_tags.append(str(row["tag"]) if pd.notna(row["tag"]) else "")
            scene_counter += 1

        first = group.iloc[0]
        quiz_movies.append({
            "id": movie_id,
            "title": title,
            "year": int(year) if pd.notna(year) else None,
            "genres": first["genres_clean"] if pd.notna(first["genres_clean"]) else "",
            "rating": round(float(first["vote_average_num"]), 1) if pd.notna(first["vote_average_num"]) else None,
            "overview": first["overview"] if pd.notna(first["overview"]) else "",
            "poster_path": first["poster_path"] if pd.notna(first["poster_path"]) else "",
            "scenes": scene_files,
            "scene_tags": scene_tags,
        })

    with open(os.path.join(EXPORT_DIR, "quiz_bank.json"), "w", encoding="utf-8") as f:
        json.dump(quiz_movies, f, ensure_ascii=False, indent=2)

    # 4. Autocomplete & Kamus Panas-Dingin
    all_titles = sorted(
        set(
            [m["title"] for m in quiz_movies]
            + df_movies["title"].dropna().astype(str).unique().tolist()
        )
    )
    with open(os.path.join(EXPORT_DIR, "autocomplete_titles.json"), "w", encoding="utf-8") as f:
        json.dump(all_titles, f, ensure_ascii=False)

    movie_lookup = {}
    for _, row in df_movies_by_t.iterrows():
        nt = row["norm_title"]
        if not nt:
            continue
        yr = int(row["tmdb_year"]) if pd.notna(row["tmdb_year"]) else None
        g_list = [g.strip() for g in str(row["genres_clean"]).split(",") if g.strip()]
        movie_lookup[nt] = {"y": yr, "g": g_list}

    for m in quiz_movies:
        nt = normalize_text(m["title"])
        g_list = [g.strip() for g in str(m["genres"]).split(",") if g.strip()]
        if nt not in movie_lookup:
            movie_lookup[nt] = {"y": m["year"], "g": g_list}
        else:
            if movie_lookup[nt]["y"] is None and m["year"] is not None:
                movie_lookup[nt]["y"] = m["year"]
            if not movie_lookup[nt]["g"] and g_list:
                movie_lookup[nt]["g"] = g_list

    with open(os.path.join(EXPORT_DIR, "movie_lookup.json"), "w", encoding="utf-8") as f:
        json.dump(movie_lookup, f, ensure_ascii=False)

    # 5. Paket Ronde Bonus (176 PNG scene-movie-face-expression)
    mystery_bank = []
    m_counter = 1
    if os.path.exists(MYSTERY_SRC):
        for r, _, files in os.walk(MYSTERY_SRC):
            for fname in sorted(files):
                if fname.lower().endswith((".png", ".jpg", ".jpeg")):
                    src = os.path.join(r, fname)
                    ext = os.path.splitext(fname)[1].lower() or ".png"
                    safe_m = f"m_{m_counter:04d}{ext}"
                    shutil.copy2(src, os.path.join(mystery_out_dir, safe_m))
                    mystery_bank.append({"id": f"m_{m_counter:04d}", "file": safe_m})
                    m_counter += 1

    with open(os.path.join(EXPORT_DIR, "mystery_bank.json"), "w", encoding="utf-8") as f:
        json.dump(mystery_bank, f, ensure_ascii=False, indent=2)

    # 6. Kompres ke ZIP
    with zipfile.ZipFile(ZIP_OUT_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for r, _, files in os.walk(EXPORT_DIR):
            for file in files:
                full = os.path.join(r, file)
                rel = os.path.relpath(full, EXPORT_DIR)
                zf.write(full, rel)

    print(f"Film di quiz_bank.json  : {len(quiz_movies)}")
    print(f"Total adegan utama      : {scene_counter - 1}")
    print(f"Kamus Panas-Dingin      : {len(movie_lookup)} film")
    print(f"Ronde Bonus (PNG)       : {len(mystery_bank)} gambar")
    print(f"ZIP siap unduh          : {ZIP_OUT_PATH} ({os.path.getsize(ZIP_OUT_PATH) / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
