from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
import hashlib
import json
import random
import re
import string
import uuid

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SCENES_DIR = DATA_DIR / "scenes"
MYSTERY_DIR = DATA_DIR / "mystery_scenes"
FRONTEND_DIR = BASE_DIR / "frontend"

QUIZ_BANK_PATH = DATA_DIR / "quiz_bank.json"
TITLES_PATH = DATA_DIR / "autocomplete_titles.json"
LOOKUP_PATH = DATA_DIR / "movie_lookup.json"
MYSTERY_BANK_PATH = DATA_DIR / "mystery_bank.json"
COMMUNITY_LABELS_PATH = DATA_DIR / "community_labels.json"

TMDB_POSTER_BASE = "https://image.tmdb.org/t/p/w500"
MAX_ATTEMPTS = 5
GAUNTLET_SIZE = 5
CONSENSUS_THRESHOLD = 3

state: dict = {
    "quiz_bank": [],
    "titles": [],
    "titles_lower": [],
    "movie_lookup": {},
    "mystery_bank": [],
    "community_labels": {},
    "active_rounds": {},
}


def normalize_title(text: str) -> str:
    text = text.lower().replace("-", " ")
    text = re.sub(r"[^a-z0-9\s]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def mask_title_pattern(title: str) -> str:
    return " ".join(
        w if len(w) <= 1 else w[0] + "_" * (len(w) - 1)
        for w in title.split()
    )


def sanitize_overview(overview: str, title: str) -> str:
    if not overview:
        return ""
    cleaned = re.sub(re.escape(title), "[JUDUL DISENSOR]", overview, flags=re.IGNORECASE)
    return cleaned[:220] + ("..." if len(cleaned) > 220 else "")


def build_hints(movie: dict, wrong_count: int) -> dict:
    hints: dict = {}
    if wrong_count >= 1 and movie.get("year"):
        hints["year"] = movie["year"]
    if wrong_count >= 2 and movie.get("genres"):
        hints["genres"] = movie["genres"]
    if wrong_count >= 3:
        hints["pattern"] = mask_title_pattern(movie["title"])
        if movie.get("rating"):
            hints["rating"] = movie["rating"]
    if wrong_count >= 4 and movie.get("overview"):
        hints["overview"] = sanitize_overview(movie["overview"], movie["title"])
    return hints


def compute_proximity(guess_text: str, target_movie: dict) -> dict | None:
    """Bandingkan tahun & genre film tebakan dengan film jawaban (Panas-Dingin)."""
    guess_info = state["movie_lookup"].get(normalize_title(guess_text))
    if not guess_info:
        return None

    result: dict = {}

    # 1. Perbandingan Tahun Rilis
    guess_year = guess_info.get("y")
    target_year = target_movie.get("year")
    if guess_year and target_year:
        diff = int(target_year) - int(guess_year)
        if diff == 0:
            result["year"] = {"status": "exact", "label": f"Tahun 🎯 Sama ({guess_year})"}
        elif diff > 0:
            result["year"] = {"status": "newer", "label": f"Tahun 🔼 Lebih Baru dari {guess_year}"}
        else:
            result["year"] = {"status": "older", "label": f"Tahun 🔽 Lebih Lama dari {guess_year}"}

    # 2. Perbandingan Genre
    guess_genres = set(guess_info.get("g") or [])
    target_genres = {
        g.strip() for g in (target_movie.get("genres") or "").split(",") if g.strip()
    }
    if guess_genres and target_genres:
        overlap = sorted(guess_genres & target_genres)
        if overlap and guess_genres == target_genres:
            result["genre"] = {"status": "exact", "label": f"Genre 🎯 Cocok ({', '.join(overlap)})"}
        elif overlap:
            result["genre"] = {"status": "partial", "label": f"Genre 🟨 Mirip ({', '.join(overlap)})"}
        else:
            result["genre"] = {"status": "none", "label": "Genre ❌ Beda"}

    return result or None


def build_emoji_row(history: list[dict]) -> str:
    cells = []
    for item in history:
        if item["correct"]:
            cells.append("🟩")
        elif item["skipped"]:
            cells.append("⬛")
        else:
            cells.append("🟥")
    while len(cells) < MAX_ATTEMPTS:
        cells.append("⬜")
    return "".join(cells[:MAX_ATTEMPTS])


def format_answer(movie: dict) -> dict:
    poster_path = movie.get("poster_path") or ""
    poster_url = f"{TMDB_POSTER_BASE}{poster_path}" if poster_path.startswith("/") else None
    return {
        "title": movie["title"],
        "year": movie.get("year"),
        "genres": movie.get("genres") or "",
        "rating": movie.get("rating"),
        "overview": movie.get("overview") or "",
        "poster_url": poster_url,
    }


def get_daily_movie(today_str: str) -> dict:
    bank = state["quiz_bank"]
    digest = hashlib.sha256(f"apkfilm-daily-{today_str}".encode("utf-8")).hexdigest()
    idx = int(digest, 16) % len(bank)
    return bank[idx]


def get_gauntlet_movies(code: str) -> list[dict]:
    bank = state["quiz_bank"]
    count = min(GAUNTLET_SIZE, len(bank))
    rng = random.Random(f"apkfilm-gauntlet-{code.upper()}")
    return rng.sample(bank, count)


def generate_gauntlet_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(random.choices(alphabet, k=6))


def save_community_labels():
    with open(COMMUNITY_LABELS_PATH, "w", encoding="utf-8") as f:
        json.dump(state["community_labels"], f, ensure_ascii=False, indent=2)


def summarize_mystery_votes(mystery_id: str) -> dict:
    entry = state["community_labels"].get(mystery_id, {})
    votes_map = entry.get("votes", {})
    ranked = sorted(
        votes_map.values(),
        key=lambda v: v["count"],
        reverse=True,
    )
    total_votes = sum(v["count"] for v in ranked)
    consensus = ranked[0]["display"] if ranked and ranked[0]["count"] >= CONSENSUS_THRESHOLD else None
    return {
        "total_votes": total_votes,
        "consensus_title": consensus,
        "consensus_threshold": CONSENSUS_THRESHOLD,
        "top_votes": ranked[:5],
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not QUIZ_BANK_PATH.exists() or not TITLES_PATH.exists() or not SCENES_DIR.exists():
        raise RuntimeError(
            f"Data game belum lengkap di {DATA_DIR}. Ekstrak apk_film_game_data.zip ke folder data/."
        )

    with open(QUIZ_BANK_PATH, "r", encoding="utf-8") as f:
        quiz_bank = [m for m in json.load(f) if m.get("scenes")]

    with open(TITLES_PATH, "r", encoding="utf-8") as f:
        titles = json.load(f)

    # Muat kamus Panas-Dingin (fallback ke quiz_bank jika ZIP belum diperbarui)
    movie_lookup: dict = {}
    if LOOKUP_PATH.exists():
        with open(LOOKUP_PATH, "r", encoding="utf-8") as f:
            movie_lookup = json.load(f)
    for m in quiz_bank:
        nt = normalize_title(m["title"])
        g_list = [g.strip() for g in (m.get("genres") or "").split(",") if g.strip()]
        if nt not in movie_lookup:
            movie_lookup[nt] = {"y": m.get("year"), "g": g_list}

    # Muat ronde bonus (opsional jika sudah ada di ZIP)
    mystery_bank = []
    if MYSTERY_BANK_PATH.exists() and MYSTERY_DIR.exists():
        with open(MYSTERY_BANK_PATH, "r", encoding="utf-8") as f:
            mystery_bank = json.load(f)

    community_labels = {}
    if COMMUNITY_LABELS_PATH.exists():
        with open(COMMUNITY_LABELS_PATH, "r", encoding="utf-8") as f:
            community_labels = json.load(f)

    state["quiz_bank"] = quiz_bank
    state["titles"] = titles
    state["titles_lower"] = [t.lower() for t in titles]
    state["movie_lookup"] = movie_lookup
    state["mystery_bank"] = mystery_bank
    state["community_labels"] = community_labels

    print(
        f"APK FILM siap! Bank soal: {len(quiz_bank)} film | "
        f"Kamus Panas-Dingin: {len(movie_lookup)} | Bonus Misteri: {len(mystery_bank)} gambar."
    )
    yield
    state["active_rounds"].clear()


app = FastAPI(title="APK FILM — Game Tebak Film", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StartRoundRequest(BaseModel):
    mode: str = "endless"  # "daily" | "gauntlet" | "endless"
    exclude_ids: list[int] = []
    gauntlet_code: str | None = None
    gauntlet_index: int = 0


class GuessRequest(BaseModel):
    guess: str = ""
    skip: bool = False


class MysteryVoteRequest(BaseModel):
    title: str


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "today": date.today().isoformat(),
        "total_movies": len(state["quiz_bank"]),
        "total_titles": len(state["titles"]),
        "total_mystery": len(state["mystery_bank"]),
    }


@app.get("/api/titles")
async def search_titles(
    q: str = Query(default="", min_length=1, max_length=100),
    limit: int = Query(default=10, ge=1, le=20),
):
    query = q.strip().lower()
    if not query:
        return {"titles": []}

    starts_with = []
    contains = []
    for orig, low in zip(state["titles"], state["titles_lower"]):
        if low.startswith(query):
            starts_with.append(orig)
        elif query in low:
            contains.append(orig)
        if len(starts_with) >= limit:
            break

    return {"titles": (starts_with + contains)[:limit]}


@app.post("/api/round/start")
async def start_round(payload: StartRoundRequest):
    bank = state["quiz_bank"]
    if not bank:
        raise HTTPException(status_code=500, detail="Bank soal kosong.")

    mode = payload.mode if payload.mode in ("daily", "gauntlet", "endless") else "endless"
    daily_date = None
    gauntlet_code = None
    gauntlet_index = 0
    gauntlet_total = 0

    if mode == "daily":
        daily_date = date.today().isoformat()
        movie = get_daily_movie(daily_date)
    elif mode == "gauntlet":
        raw_code = re.sub(r"[^A-Za-z0-9]", "", payload.gauntlet_code or "").upper()[:12]
        gauntlet_code = raw_code or generate_gauntlet_code()
        gauntlet_movies = get_gauntlet_movies(gauntlet_code)
        gauntlet_total = len(gauntlet_movies)
        gauntlet_index = max(0, min(payload.gauntlet_index, gauntlet_total - 1))
        movie = gauntlet_movies[gauntlet_index]
    else:
        excluded = set(payload.exclude_ids)
        candidates = [m for m in bank if m["id"] not in excluded] or bank
        movie = random.choice(candidates)

    # Pertahankan urutan Director's Cut (sulit -> mudah)
    scenes = list(movie["scenes"])
    scene_tags = list(movie.get("scene_tags") or [])

    round_id = uuid.uuid4().hex
    state["active_rounds"][round_id] = {
        "mode": mode,
        "daily_date": daily_date,
        "gauntlet_code": gauntlet_code,
        "gauntlet_index": gauntlet_index,
        "gauntlet_total": gauntlet_total,
        "movie": movie,
        "scenes": scenes,
        "scene_tags": scene_tags,
        "attempts": 0,
        "history": [],
        "status": "playing",
    }

    if len(state["active_rounds"]) > 600:
        state["active_rounds"].pop(next(iter(state["active_rounds"])), None)

    return {
        "round_id": round_id,
        "mode": mode,
        "daily_date": daily_date,
        "gauntlet_code": gauntlet_code,
        "gauntlet_index": gauntlet_index,
        "gauntlet_total": gauntlet_total,
        "movie_id": movie["id"],
        "status": "playing",
        "attempt": 0,
        "max_attempts": MAX_ATTEMPTS,
        "total_scenes": len(scenes),
        "unlocked_scenes": [f"/scenes/{scenes[0]}"],
        "unlocked_tags": scene_tags[:1],
        "hints": {},
        "history": [],
        "total_movies_in_bank": len(bank),
    }


@app.post("/api/round/{round_id}/guess")
async def submit_guess(round_id: str, payload: GuessRequest):
    round_data = state["active_rounds"].get(round_id)
    if not round_data:
        raise HTTPException(status_code=404, detail="Sesi ronde tidak ditemukan. Mulai ronde baru.")

    movie = round_data["movie"]
    scenes = round_data["scenes"]
    scene_tags = round_data["scene_tags"]

    if round_data["status"] != "playing":
        return {
            "round_id": round_id,
            "mode": round_data["mode"],
            "status": round_data["status"],
            "attempt": round_data["attempts"],
            "max_attempts": MAX_ATTEMPTS,
            "unlocked_scenes": [f"/scenes/{s}" for s in scenes],
            "unlocked_tags": scene_tags,
            "hints": build_hints(movie, MAX_ATTEMPTS),
            "history": round_data["history"],
            "emoji_row": build_emoji_row(round_data["history"]),
            "answer": format_answer(movie),
        }

    guess_text = payload.guess.strip()
    if not payload.skip and not guess_text:
        raise HTTPException(status_code=400, detail="Ketik judul film atau klik tombol Lewati.")

    round_data["attempts"] += 1
    is_correct = (not payload.skip) and (
        normalize_title(guess_text) == normalize_title(movie["title"])
    )

    proximity = None
    if not payload.skip and not is_correct:
        proximity = compute_proximity(guess_text, movie)

    round_data["history"].append({
        "guess": "Dilewati" if payload.skip else guess_text,
        "correct": is_correct,
        "skipped": payload.skip,
        "proximity": proximity,
    })

    if is_correct or round_data["attempts"] >= MAX_ATTEMPTS:
        round_data["status"] = "won" if is_correct else "lost"
        return {
            "round_id": round_id,
            "mode": round_data["mode"],
            "daily_date": round_data["daily_date"],
            "gauntlet_code": round_data["gauntlet_code"],
            "gauntlet_index": round_data["gauntlet_index"],
            "gauntlet_total": round_data["gauntlet_total"],
            "status": round_data["status"],
            "attempt": round_data["attempts"],
            "max_attempts": MAX_ATTEMPTS,
            "unlocked_scenes": [f"/scenes/{s}" for s in scenes],
            "unlocked_tags": scene_tags,
            "hints": build_hints(movie, MAX_ATTEMPTS),
            "history": round_data["history"],
            "emoji_row": build_emoji_row(round_data["history"]),
            "answer": format_answer(movie),
        }

    unlocked_count = min(round_data["attempts"] + 1, len(scenes))
    return {
        "round_id": round_id,
        "mode": round_data["mode"],
        "status": "playing",
        "attempt": round_data["attempts"],
        "max_attempts": MAX_ATTEMPTS,
        "unlocked_scenes": [f"/scenes/{s}" for s in scenes[:unlocked_count]],
        "unlocked_tags": scene_tags[:unlocked_count],
        "hints": build_hints(movie, round_data["attempts"]),
        "history": round_data["history"],
    }


# --- Ronde Bonus: Bantu Labeli 176 PNG scene-movie-face-expression ---
@app.get("/api/mystery/next")
async def get_next_mystery(exclude: str = Query(default="")):
    bank = state["mystery_bank"]
    if not bank:
        raise HTTPException(
            status_code=404,
            detail="Dataset Ronde Bonus belum tersedia. Jalankan skrip Kaggle terbaru lalu ekstrak ke folder data/.",
        )

    excluded = {x.strip() for x in exclude.split(",") if x.strip()}
    candidates = [m for m in bank if m["id"] not in excluded] or bank
    chosen = random.choice(candidates)
    summary = summarize_mystery_votes(chosen["id"])

    return {
        "mystery_id": chosen["id"],
        "image_url": f"/mystery_scenes/{chosen['file']}",
        "total_images": len(bank),
        "total_votes": summary["total_votes"],
        "has_consensus": summary["consensus_title"] is not None,
    }


@app.post("/api/mystery/{mystery_id}/vote")
async def vote_mystery(mystery_id: str, payload: MysteryVoteRequest):
    valid_ids = {m["id"] for m in state["mystery_bank"]}
    if mystery_id not in valid_ids:
        raise HTTPException(status_code=404, detail="Gambar misteri tidak ditemukan.")

    title = payload.title.strip()
    if len(title) < 1 or len(title) > 120:
        raise HTTPException(status_code=400, detail="Masukkan judul film yang valid.")

    norm = normalize_title(title)
    if not norm:
        raise HTTPException(status_code=400, detail="Judul film tidak valid.")

    entry = state["community_labels"].setdefault(mystery_id, {"votes": {}})
    votes = entry["votes"]
    if norm in votes:
        votes[norm]["count"] += 1
    else:
        votes[norm] = {"display": title, "count": 1}

    save_community_labels()
    summary = summarize_mystery_votes(mystery_id)
    return {
        "mystery_id": mystery_id,
        "your_vote": title,
        **summary,
    }


# Sajikan aset gambar & frontend
if SCENES_DIR.exists():
    app.mount("/scenes", StaticFiles(directory=str(SCENES_DIR)), name="scenes")

if MYSTERY_DIR.exists():
    app.mount("/mystery_scenes", StaticFiles(directory=str(MYSTERY_DIR)), name="mystery_scenes")

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
async def serve_frontend():
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="frontend/index.html belum dibuat.")
    return FileResponse(str(index_file))
