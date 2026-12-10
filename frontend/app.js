// APK FILM — Frontend Logic (Iterasi 3: Daily, Duel 5 Film, Mode Bebas, Bonus Misteri)

const modeButtons = document.querySelectorAll(".mode-btn");
const modeBanner = document.getElementById("modeBanner");
const mainGameCard = document.getElementById("mainGameCard");
const mysteryCard = document.getElementById("mysteryCard");

// Main Game DOM
const sceneImage = document.getElementById("sceneImage");
const shotTagBadge = document.getElementById("shotTagBadge");
const sceneOverlay = document.getElementById("sceneOverlay");
const sceneTabs = document.getElementById("sceneTabs");
const hintsPanel = document.getElementById("hintsPanel");
const hintsContent = document.getElementById("hintsContent");
const guessForm = document.getElementById("guessForm");
const guessInput = document.getElementById("guessInput");
const autocompleteList = document.getElementById("autocompleteList");
const submitBtn = document.getElementById("submitBtn");
const skipBtn = document.getElementById("skipBtn");
const feedbackMsg = document.getElementById("feedbackMsg");
const attemptsCounter = document.getElementById("attemptsCounter");
const historyList = document.getElementById("historyList");
const resultBanner = document.getElementById("resultBanner");
const resultStatus = document.getElementById("resultStatus");
const answerPosterWrap = document.getElementById("answerPosterWrap");
const answerTitle = document.getElementById("answerTitle");
const answerMeta = document.getElementById("answerMeta");
const answerOverview = document.getElementById("answerOverview");
const copyResultBtn = document.getElementById("copyResultBtn");
const nextRoundBtn = document.getElementById("nextRoundBtn");

// Gauntlet Summary DOM
const gauntletSummary = document.getElementById("gauntletSummary");
const gauntletScoreText = document.getElementById("gauntletScoreText");
const gauntletEmojiGrid = document.getElementById("gauntletEmojiGrid");
const copyGauntletScoreBtn = document.getElementById("copyGauntletScoreBtn");
const copyGauntletLinkBtn = document.getElementById("copyGauntletLinkBtn");
const newGauntletBtn = document.getElementById("newGauntletBtn");

// Mystery Bonus DOM
const mysteryImage = document.getElementById("mysteryImage");
const mysteryOverlay = document.getElementById("mysteryOverlay");
const mysteryMetaBar = document.getElementById("mysteryMetaBar");
const mysteryForm = document.getElementById("mysteryForm");
const mysteryInput = document.getElementById("mysteryInput");
const mysteryAutocomplete = document.getElementById("mysteryAutocomplete");
const mysteryVoteBtn = document.getElementById("mysteryVoteBtn");
const mysterySkipBtn = document.getElementById("mysterySkipBtn");
const mysteryError = document.getElementById("mysteryError");
const mysteryVotesBox = document.getElementById("mysteryVotesBox");
const mysteryConsensusBadge = document.getElementById("mysteryConsensusBadge");
const mysteryVotesList = document.getElementById("mysteryVotesList");
const mysteryNextBtn = document.getElementById("mysteryNextBtn");

// Stats & Toast DOM
const streakValue = document.getElementById("streakValue");
const bestStreakValue = document.getElementById("bestStreakValue");
const winsValue = document.getElementById("winsValue");
const toastEl = document.getElementById("toast");

// Game State
let currentMode = "daily"; // "daily" | "gauntlet" | "endless" | "mystery"
let currentRoundId = null;
let currentDailyDate = null;
let lastEmojiRow = "";
let unlockedScenes = [];
let unlockedTags = [];
let totalScenes = 1;
let activeSceneIdx = 0;
let maxAttempts = 5;
let playedMovieIds = [];

// Gauntlet State
let gauntletCode = null;
let gauntletIndex = 0;
let gauntletTotal = 5;
let gauntletResults = []; // [{ index, won, emojiRow, title }]

// Mystery State
let currentMysteryId = null;
let seenMysteryIds = [];

// LocalStorage Stats
let stats = {
  streak: Number(localStorage.getItem("apkfilm_streak") || 0),
  bestStreak: Number(localStorage.getItem("apkfilm_best_streak") || 0),
  wins: Number(localStorage.getItem("apkfilm_wins") || 0),
};

let toastTimer = null;

function showToast(message) {
  toastEl.textContent = message;
  toastEl.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.add("hidden"), 2500);
}

async function copyToClipboard(text, successMsg) {
  try {
    await navigator.clipboard.writeText(text);
    showToast(successMsg);
  } catch {
    showToast("Gagal menyalin ke clipboard.");
  }
}

function escapeHtml(text) {
  if (text === null || text === undefined) return "";
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderStats() {
  streakValue.textContent = stats.streak;
  bestStreakValue.textContent = stats.bestStreak;
  winsValue.textContent = stats.wins;
}

function saveStats() {
  localStorage.setItem("apkfilm_streak", String(stats.streak));
  localStorage.setItem("apkfilm_best_streak", String(stats.bestStreak));
  localStorage.setItem("apkfilm_wins", String(stats.wins));
  renderStats();
}

function showFeedback(msg) {
  feedbackMsg.textContent = msg;
  feedbackMsg.classList.remove("hidden");
}

function hideFeedback() {
  feedbackMsg.classList.add("hidden");
}

function setControlsEnabled(enabled) {
  guessInput.disabled = !enabled;
  submitBtn.disabled = !enabled;
  skipBtn.disabled = !enabled;
}

// --- Reusable Autocomplete Controller ---
function setupAutocomplete(inputEl, listEl) {
  let items = [];
  let activeIdx = -1;
  let timer = null;

  function close() {
    items = [];
    activeIdx = -1;
    listEl.innerHTML = "";
    listEl.classList.add("hidden");
  }

  function highlight() {
    const nodes = listEl.querySelectorAll(".autocomplete-item");
    nodes.forEach((el, idx) => {
      el.classList.toggle("active", idx === activeIdx);
      if (idx === activeIdx) el.scrollIntoView({ block: "nearest" });
    });
  }

  function render(titles) {
    items = titles;
    activeIdx = -1;
    listEl.innerHTML = "";
    if (!titles.length) {
      listEl.classList.add("hidden");
      return;
    }
    titles.forEach((title) => {
      const li = document.createElement("li");
      li.className = "autocomplete-item";
      li.textContent = title;
      li.addEventListener("mousedown", (e) => {
        e.preventDefault();
        inputEl.value = title;
        close();
        inputEl.focus();
      });
      listEl.appendChild(li);
    });
    listEl.classList.remove("hidden");
  }

  inputEl.addEventListener("input", () => {
    const q = inputEl.value.trim();
    clearTimeout(timer);
    if (!q) {
      close();
      return;
    }
    timer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/titles?q=${encodeURIComponent(q)}&limit=10`);
        const data = await res.json();
        render(data.titles || []);
      } catch {
        close();
      }
    }, 150);
  });

  inputEl.addEventListener("keydown", (e) => {
    if (listEl.classList.contains("hidden")) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      activeIdx = (activeIdx + 1) % items.length;
      highlight();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      activeIdx = (activeIdx - 1 + items.length) % items.length;
      highlight();
    } else if (e.key === "Enter" && activeIdx >= 0) {
      e.preventDefault();
      inputEl.value = items[activeIdx];
      close();
    } else if (e.key === "Escape") {
      close();
    }
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".input-wrapper")) close();
  });

  return { close };
}

const mainAC = setupAutocomplete(guessInput, autocompleteList);
const mysteryAC = setupAutocomplete(mysteryInput, mysteryAutocomplete);

// --- Mode Banner ---
function renderModeBanner() {
  if (currentMode === "daily") {
    modeBanner.innerHTML = `
      <div>📅 <strong>Daily Challenge</strong> · Soal resmi tanggal <strong>${escapeHtml(currentDailyDate || "Hari Ini")}</strong></div>
      <div class="mode-banner-actions">
        <span style="color: var(--text-muted); font-size: 0.82rem;">1 film identik untuk semua pemain</span>
      </div>
    `;
    modeBanner.classList.remove("hidden");
  } else if (currentMode === "gauntlet") {
    const codeDisplay = escapeHtml(gauntletCode || "------");
    const stepText = `Film ${Math.min(gauntletIndex + 1, gauntletTotal)} / ${gauntletTotal}`;
    modeBanner.innerHTML = `
      <div>⚔️ <strong>Duel 5 Film</strong> · Kode: <strong>${codeDisplay}</strong> (${stepText})</div>
      <div class="mode-banner-actions">
        <button type="button" id="bannerCopyLinkBtn" class="btn-secondary btn-sm">🔗 Salin Link</button>
        <button type="button" id="bannerNewGauntletBtn" class="btn-secondary btn-sm">🎲 Kode Baru</button>
      </div>
    `;
    modeBanner.classList.remove("hidden");

    document.getElementById("bannerCopyLinkBtn")?.addEventListener("click", () => {
      const url = `${window.location.origin}/?gauntlet=${encodeURIComponent(gauntletCode)}`;
      copyToClipboard(url, "Link Duel 5 Film berhasil disalin!");
    });
    document.getElementById("bannerNewGauntletBtn")?.addEventListener("click", () => {
      startFreshGauntlet(null);
    });
  } else {
    modeBanner.classList.add("hidden");
  }
}

// --- Scene & Hints Rendering ---
function updateActiveScene(index) {
  activeSceneIdx = index;
  sceneImage.src = unlockedScenes[index] || "";
  const tag = unlockedTags[index] || "";
  if (tag) {
    shotTagBadge.textContent = `Shot: ${tag}`;
    shotTagBadge.classList.remove("hidden");
  } else {
    shotTagBadge.classList.add("hidden");
  }
  renderSceneTabs();
}

function renderSceneTabs() {
  sceneTabs.innerHTML = "";
  const tabCount = Math.max(totalScenes, unlockedScenes.length);
  for (let i = 0; i < tabCount; i++) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `scene-tab${i === activeSceneIdx ? " active" : ""}`;
    const isUnlocked = i < unlockedScenes.length;
    btn.disabled = !isUnlocked;
    btn.textContent = isUnlocked ? `Adegan ${i + 1}` : `🔒 ${i + 1}`;
    btn.addEventListener("click", () => updateActiveScene(i));
    sceneTabs.appendChild(btn);
  }
}

function renderHints(hints) {
  const rows = [];
  if (hints.year) rows.push(`<div><strong>Tahun Rilis:</strong> ${escapeHtml(hints.year)}</div>`);
  if (hints.genres) rows.push(`<div><strong>Genre:</strong> ${escapeHtml(hints.genres)}</div>`);
  if (hints.rating) rows.push(`<div><strong>Rating TMDB:</strong> ★ ${escapeHtml(hints.rating)} / 10</div>`);
  if (hints.pattern) {
    rows.push(`<div><strong>Pola Judul:</strong> <span class="hint-pattern">${escapeHtml(hints.pattern)}</span></div>`);
  }
  if (hints.overview) rows.push(`<div><strong>Sinopsis:</strong> ${escapeHtml(hints.overview)}</div>`);

  if (!rows.length) {
    hintsPanel.classList.add("hidden");
    return;
  }
  hintsContent.innerHTML = rows.join("");
  hintsPanel.classList.remove("hidden");
}

function renderHistory(history, attempt) {
  attemptsCounter.textContent = `${attempt} / ${maxAttempts}`;
  historyList.innerHTML = "";

  history.forEach((item, idx) => {
    const div = document.createElement("div");
    const cls = item.correct ? "correct" : "wrong";
    const icon = item.correct ? "✅" : item.skipped ? "⏭️" : "❌";

    let proxHtml = "";
    if (item.proximity) {
      const chips = [];
      if (item.proximity.year) {
        const st = escapeHtml(item.proximity.year.status);
        chips.push(`<span class="prox-chip prox-${st}">${escapeHtml(item.proximity.year.label)}</span>`);
      }
      if (item.proximity.genre) {
        const st = escapeHtml(item.proximity.genre.status);
        chips.push(`<span class="prox-chip prox-${st}">${escapeHtml(item.proximity.genre.label)}</span>`);
      }
      if (chips.length) {
        proxHtml = `<div class="proximity-row">${chips.join("")}</div>`;
      }
    }

    div.className = `history-item ${cls}`;
    div.innerHTML = `
      <div class="history-top">
        <span>${icon}</span>
        <span><strong>#${idx + 1}</strong> ${escapeHtml(item.guess)}</span>
      </div>
      ${proxHtml}
    `;
    historyList.appendChild(div);
  });
}

function renderResult(data) {
  setControlsEnabled(false);
  mainAC.close();
  lastEmojiRow = data.emoji_row || "";

  const ans = data.answer;
  if (data.status === "won") {
    resultStatus.className = "result-status won";
    resultStatus.textContent = `🎉 Benar! Kamu menebaknya pada percobaan ke-${data.attempt}.`;
    stats.streak += 1;
    stats.wins += 1;
    if (stats.streak > stats.bestStreak) stats.bestStreak = stats.streak;
  } else {
    resultStatus.className = "result-status lost";
    resultStatus.textContent = "😢 Kesempatan habis! Ini jawaban filmnya:";
    stats.streak = 0;
  }
  saveStats();

  const yearStr = ans.year ? ` (${ans.year})` : "";
  answerTitle.textContent = `${ans.title}${yearStr}`;

  const chips = [];
  if (ans.rating) chips.push(`<span class="meta-chip">★ ${escapeHtml(ans.rating)} / 10</span>`);
  if (ans.genres) chips.push(`<span class="meta-chip">${escapeHtml(ans.genres)}</span>`);
  answerMeta.innerHTML = chips.join("");
  answerOverview.textContent = ans.overview || "Sinopsis belum tersedia untuk film ini.";

  if (ans.poster_url) {
    answerPosterWrap.innerHTML = `<img src="${escapeHtml(ans.poster_url)}" alt="Poster ${escapeHtml(ans.title)}" onerror="this.parentElement.textContent='Poster tidak tersedia'" />`;
  } else {
    answerPosterWrap.textContent = "Poster tidak tersedia";
  }

  // Konfigurasi tombol aksi sesuai mode
  if (currentMode === "daily") {
    copyResultBtn.classList.remove("hidden");
    nextRoundBtn.textContent = "Main Mode Bebas →";
  } else if (currentMode === "gauntlet") {
    copyResultBtn.classList.add("hidden");
    gauntletResults.push({
      index: gauntletIndex,
      won: data.status === "won",
      emojiRow: lastEmojiRow,
      title: ans.title,
    });

    if (gauntletIndex + 1 < gauntletTotal) {
      nextRoundBtn.textContent = `Lanjut Film ${gauntletIndex + 2} / ${gauntletTotal} →`;
    } else {
      nextRoundBtn.textContent = "Lihat Hasil Akhir Duel 🏆";
    }
  } else {
    copyResultBtn.classList.remove("hidden");
    nextRoundBtn.textContent = "Film Berikutnya →";
  }

  resultBanner.classList.remove("hidden");
  nextRoundBtn.focus();
}

function renderGauntletSummary() {
  resultBanner.classList.add("hidden");
  const totalWins = gauntletResults.filter((r) => r.won).length;
  gauntletScoreText.textContent = `Kode Duel ${gauntletCode} · Skor Akhir: ${totalWins} / ${gauntletTotal} Film Benar`;
  gauntletEmojiGrid.innerHTML = gauntletResults
    .map((r, i) => `<div>Film #${i + 1}: ${r.emojiRow} ${r.won ? "✅" : "❌"}</div>`)
    .join("");
  gauntletSummary.classList.remove("hidden");
}

// --- Round API Calls ---
async function startNewRound() {
  hideFeedback();
  mainAC.close();
  resultBanner.classList.add("hidden");
  gauntletSummary.classList.add("hidden");
  hintsPanel.classList.add("hidden");
  historyList.innerHTML = "";
  guessInput.value = "";
  sceneOverlay.classList.remove("hidden");
  setControlsEnabled(false);

  const payload = {
    mode: currentMode,
    exclude_ids: currentMode === "endless" ? playedMovieIds : [],
    gauntlet_code: currentMode === "gauntlet" ? gauntletCode : null,
    gauntlet_index: currentMode === "gauntlet" ? gauntletIndex : 0,
  };

  try {
    const res = await fetch("/api/round/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Gagal memuat ronde baru.");

    currentRoundId = data.round_id;
    currentDailyDate = data.daily_date;

    if (currentMode === "gauntlet") {
      gauntletCode = data.gauntlet_code;
      gauntletIndex = data.gauntlet_index;
      gauntletTotal = data.gauntlet_total;
      const newUrl = `${window.location.pathname}?gauntlet=${encodeURIComponent(gauntletCode)}`;
      window.history.replaceState({}, "", newUrl);
    }

    if (currentMode === "endless") {
      playedMovieIds.push(data.movie_id);
      if (playedMovieIds.length >= data.total_movies_in_bank) {
        playedMovieIds = [];
      }
    }

    maxAttempts = data.max_attempts;
    totalScenes = data.total_scenes;
    unlockedScenes = data.unlocked_scenes || [];
    unlockedTags = data.unlocked_tags || [];

    renderModeBanner();
    updateActiveScene(0);
    renderHistory([], 0);
    setControlsEnabled(true);
    guessInput.focus();
  } catch (err) {
    showFeedback(err.message || "Gagal terhubung ke server FastAPI.");
  } finally {
    sceneOverlay.classList.add("hidden");
  }
}

async function sendGuess({ guess = "", skip = false }) {
  if (!currentRoundId) return;
  hideFeedback();
  mainAC.close();
  setControlsEnabled(false);

  try {
    const res = await fetch(`/api/round/${currentRoundId}/guess`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ guess, skip }),
    });
    const data = await res.json();
    if (!res.ok) {
      showFeedback(data.detail || "Tebakan gagal diproses.");
      setControlsEnabled(true);
      return;
    }

    const prevCount = unlockedScenes.length;
    unlockedScenes = data.unlocked_scenes || unlockedScenes;
    unlockedTags = data.unlocked_tags || unlockedTags;

    if (unlockedScenes.length > prevCount) {
      updateActiveScene(unlockedScenes.length - 1);
    } else {
      renderSceneTabs();
    }

    renderHints(data.hints || {});
    renderHistory(data.history || [], data.attempt);
    guessInput.value = "";

    if (data.status === "won" || data.status === "lost") {
      renderResult(data);
    } else {
      setControlsEnabled(true);
      guessInput.focus();
    }
  } catch {
    showFeedback("Koneksi ke server terputus.");
    setControlsEnabled(true);
  }
}

// --- Mystery Bonus Mode ---
async function loadNextMystery() {
  mysteryError.classList.add("hidden");
  mysteryVotesBox.classList.add("hidden");
  mysteryConsensusBadge.classList.add("hidden");
  mysteryInput.value = "";
  mysteryInput.disabled = true;
  mysteryVoteBtn.disabled = true;
  mysteryOverlay.classList.remove("hidden");
  mysteryAC.close();

  try {
    const excludeParam = encodeURIComponent(seenMysteryIds.join(","));
    const res = await fetch(`/api/mystery/next?exclude=${excludeParam}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Gagal memuat gambar misteri.");

    currentMysteryId = data.mystery_id;
    seenMysteryIds.push(data.mystery_id);
    if (seenMysteryIds.length >= data.total_images) {
      seenMysteryIds = [];
    }

    mysteryImage.src = data.image_url;
    mysteryMetaBar.innerHTML = `
      <span>ID Gambar: <strong>${escapeHtml(data.mystery_id)}</strong></span>
      <span>Total Suara Komunitas: <strong>${data.total_votes}</strong> ${data.has_consensus ? "✅ Sudah ada konsensus" : "⏳ Butuh suara"}</span>
    `;
    mysteryInput.disabled = false;
    mysteryVoteBtn.disabled = false;
    mysteryInput.focus();
  } catch (err) {
    mysteryError.textContent = err.message || "Gagal terhubung ke server.";
    mysteryError.classList.remove("hidden");
  } finally {
    mysteryOverlay.classList.add("hidden");
  }
}

async function submitMysteryVote(title) {
  if (!currentMysteryId) return;
  mysteryError.classList.add("hidden");
  mysteryAC.close();
  mysteryInput.disabled = true;
  mysteryVoteBtn.disabled = true;

  try {
    const res = await fetch(`/api/mystery/${encodeURIComponent(currentMysteryId)}/vote`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Gagal mengirim suara.");

    if (data.consensus_title) {
      mysteryConsensusBadge.textContent = `🏆 Konsensus Komunitas: ${data.consensus_title}`;
      mysteryConsensusBadge.classList.remove("hidden");
    } else {
      mysteryConsensusBadge.classList.add("hidden");
    }

    mysteryVotesList.innerHTML = (data.top_votes || [])
      .map(
        (v) => `
          <div class="vote-row">
            <span>${escapeHtml(v.display)}</span>
            <span class="vote-count">${v.count} suara</span>
          </div>
        `
      )
      .join("");

    mysteryVotesBox.classList.remove("hidden");
    showToast(`Suara untuk "${title}" tersimpan!`);
  } catch (err) {
    mysteryError.textContent = err.message || "Gagal menyimpan suara.";
    mysteryError.classList.remove("hidden");
    mysteryInput.disabled = false;
    mysteryVoteBtn.disabled = false;
  }
}

// --- Mode Switching ---
function startFreshGauntlet(code = null) {
  gauntletCode = code;
  gauntletIndex = 0;
  gauntletResults = [];
  startNewRound();
}

function switchMode(mode, opts = {}) {
  currentMode = mode;
  modeButtons.forEach((btn) => btn.classList.toggle("active", btn.dataset.mode === mode));

  if (mode !== "gauntlet") {
    window.history.replaceState({}, "", window.location.pathname);
  }

  if (mode === "mystery") {
    modeBanner.classList.add("hidden");
    mainGameCard.classList.add("hidden");
    mysteryCard.classList.remove("hidden");
    loadNextMystery();
  } else {
    mysteryCard.classList.add("hidden");
    mainGameCard.classList.remove("hidden");
    if (mode === "gauntlet") {
      startFreshGauntlet(opts.gauntletCode || null);
    } else {
      startNewRound();
    }
  }
}

// --- Event Listeners ---
modeButtons.forEach((btn) => {
  btn.addEventListener("click", () => switchMode(btn.dataset.mode));
});

guessForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const value = guessInput.value.trim();
  if (!value) {
    showFeedback("Ketik judul film terlebih dahulu atau klik tombol Lewati.");
    return;
  }
  sendGuess({ guess: value, skip: false });
});

skipBtn.addEventListener("click", () => sendGuess({ skip: true }));

copyResultBtn.addEventListener("click", () => {
  const header =
    currentMode === "daily"
      ? `🎬 APK FILM Daily (${currentDailyDate || "Hari Ini"})`
      : "🎬 APK FILM";
  copyToClipboard(`${header}\n${lastEmojiRow}`, "Kartu skor emoji berhasil disalin!");
});

nextRoundBtn.addEventListener("click", () => {
  if (currentMode === "daily") {
    switchMode("endless");
  } else if (currentMode === "gauntlet") {
    if (gauntletIndex + 1 < gauntletTotal) {
      gauntletIndex += 1;
      startNewRound();
    } else {
      renderGauntletSummary();
    }
  } else {
    startNewRound();
  }
});

copyGauntletScoreBtn.addEventListener("click", () => {
  const wins = gauntletResults.filter((r) => r.won).length;
  const rows = gauntletResults.map((r, i) => `#${i + 1} ${r.emojiRow}`).join("\n");
  const link = `${window.location.origin}/?gauntlet=${encodeURIComponent(gauntletCode)}`;
  const text = `⚔️ APK FILM Duel 5 Film (${gauntletCode})\nSkor: ${wins}/${gauntletTotal}\n${rows}\nTantang balik: ${link}`;
  copyToClipboard(text, "Skor Duel 5 Film berhasil disalin!");
});

copyGauntletLinkBtn.addEventListener("click", () => {
  const link = `${window.location.origin}/?gauntlet=${encodeURIComponent(gauntletCode)}`;
  copyToClipboard(link, "Link tantangan berhasil disalin!");
});

newGauntletBtn.addEventListener("click", () => startFreshGauntlet(null));

mysteryForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const val = mysteryInput.value.trim();
  if (!val) {
    mysteryError.textContent = "Ketik judul film terlebih dahulu.";
    mysteryError.classList.remove("hidden");
    return;
  }
  submitMysteryVote(val);
});

mysterySkipBtn.addEventListener("click", loadNextMystery);
mysteryNextBtn.addEventListener("click", loadNextMystery);

// --- Init ---
renderStats();
const urlParams = new URLSearchParams(window.location.search);
const sharedGauntlet = urlParams.get("gauntlet");
if (sharedGauntlet) {
  switchMode("gauntlet", { gauntletCode: sharedGauntlet });
} else {
  switchMode("daily");
}
