const API = "http://localhost:8000/api";

const state = {
  page: 1,
  per_page: 24,
  search: "",
  platform: "",
  genre: "",
  from_date: "",
  to_date: "",
  sort: "release_date",
};

// --- DOM refs ---
const grid = document.getElementById("grid");
const pagination = document.getElementById("pagination");
const statusBar = document.getElementById("status-bar");
const modal = document.getElementById("modal");
const modalBody = document.getElementById("modal-body");

// --- Init ---
async function init() {
  await Promise.all([loadPlatforms(), loadGenres()]);
  await loadMovies();
  bindFilters();
}

// --- Load movies ---
async function loadMovies() {
  grid.innerHTML = `<div class="loader">Chargement...</div>`;
  pagination.innerHTML = "";

  const params = new URLSearchParams({
    page: state.page,
    per_page: state.per_page,
    sort: state.sort,
  });
  if (state.search) params.set("search", state.search);
  if (state.platform) params.set("platform", state.platform);
  if (state.genre) params.set("genre", state.genre);
  if (state.from_date) params.set("from_date", state.from_date);
  if (state.to_date) params.set("to_date", state.to_date);

  try {
    const res = await fetch(`${API}/movies?${params}`);
    const data = await res.json();
    renderMovies(data);
  } catch (e) {
    grid.innerHTML = `<div class="empty">Erreur de connexion à l'API.</div>`;
  }
}

function renderMovies(data) {
  statusBar.textContent = `${data.total} film(s) trouvé(s)`;

  if (!data.results.length) {
    grid.innerHTML = `<div class="empty">Aucun film trouvé.</div>`;
    return;
  }

  grid.innerHTML = data.results.map(m => `
    <div class="movie-card" data-id="${m.id}" tabindex="0" role="button" aria-label="${m.title}">
      ${m.poster_url
        ? `<img src="${m.poster_url}" alt="${m.title}" loading="lazy" />`
        : `<div class="no-poster">🎬</div>`}
      <div class="card-info">
        <div class="card-title">${m.title}</div>
        <div class="card-date">${formatDate(m.release_date)}</div>
        <div class="card-platforms">${(m.platforms || []).join(", ") || "—"}</div>
      </div>
    </div>
  `).join("");

  grid.querySelectorAll(".movie-card").forEach(card => {
    card.addEventListener("click", () => openModal(card.dataset.id));
    card.addEventListener("keydown", e => { if (e.key === "Enter") openModal(card.dataset.id); });
  });

  renderPagination(data.total, data.page, data.per_page);
}

function renderPagination(total, page, per_page) {
  const pages = Math.ceil(total / per_page);
  if (pages <= 1) return;

  const btns = [];
  for (let i = 1; i <= pages; i++) {
    btns.push(`<button class="${i === page ? "active" : ""}" data-page="${i}">${i}</button>`);
  }
  pagination.innerHTML = btns.join("");
  pagination.querySelectorAll("button").forEach(btn => {
    btn.addEventListener("click", () => {
      state.page = parseInt(btn.dataset.page);
      loadMovies();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });
}

// --- Modal ---
async function openModal(id) {
  modal.classList.remove("hidden");
  modalBody.innerHTML = `<div class="loader">Chargement...</div>`;

  try {
    const res = await fetch(`${API}/movies/${id}`);
    const m = await res.json();

    modalBody.innerHTML = `
      <div class="modal-inner">
        <div class="modal-poster">
          ${m.poster_url
            ? `<img src="${m.poster_url}" alt="${m.title}" />`
            : `<div class="no-poster" style="height:270px">🎬</div>`}
        </div>
        <div class="modal-details">
          <h2>${m.title}</h2>
          ${m.original_title && m.original_title !== m.title
            ? `<div class="modal-original">${m.original_title}</div>` : ""}
          <div class="modal-date">📅 ${formatDate(m.release_date) || "Date inconnue"}</div>
          ${m.genres?.length ? `<div class="modal-genres">🎭 ${m.genres.join(", ")}</div>` : ""}
          ${m.synopsis ? `<div class="modal-synopsis">${m.synopsis}</div>` : ""}
          ${m.platforms?.length ? `
            <div class="modal-platforms">
              📺 ${m.platforms.map(p => `<span>${p}</span>`).join("")}
            </div>` : ""}
          ${m.trailer_url ? `
            <div class="modal-trailer">
              <a href="${m.trailer_url}" target="_blank" rel="noopener">▶ Voir le trailer</a>
            </div>` : ""}
        </div>
      </div>
    `;
  } catch {
    modalBody.innerHTML = `<div class="empty">Impossible de charger les détails.</div>`;
  }
}

document.getElementById("modal-close").addEventListener("click", closeModal);
document.getElementById("modal-backdrop").addEventListener("click", closeModal);
document.addEventListener("keydown", e => { if (e.key === "Escape") closeModal(); });

function closeModal() { modal.classList.add("hidden"); }

// --- Filters ---
function bindFilters() {
  let searchTimer;
  document.getElementById("search").addEventListener("input", e => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.search = e.target.value;
      state.page = 1;
      loadMovies();
    }, 400);
  });

  ["filter-platform", "filter-genre", "sort"].forEach(id => {
    document.getElementById(id).addEventListener("change", e => {
      if (id === "filter-platform") state.platform = e.target.value;
      else if (id === "filter-genre") state.genre = e.target.value;
      else state.sort = e.target.value;
      state.page = 1;
      loadMovies();
    });
  });

  ["filter-from", "filter-to"].forEach(id => {
    document.getElementById(id).addEventListener("change", e => {
      if (id === "filter-from") state.from_date = e.target.value;
      else state.to_date = e.target.value;
      state.page = 1;
      loadMovies();
    });
  });
}

// --- Scrape trigger ---
document.getElementById("btn-scrape").addEventListener("click", async () => {
  const btn = document.getElementById("btn-scrape");
  btn.disabled = true;
  btn.textContent = "En cours...";
  statusBar.textContent = "Mise à jour en cours...";
  try {
    await fetch(`${API}/movies/scrape`, { method: "POST" });
    statusBar.textContent = "Mise à jour lancée en arrière-plan. Rechargement dans 15s...";
    setTimeout(() => { loadMovies(); btn.disabled = false; btn.textContent = "↻ Mettre à jour"; }, 15000);
  } catch {
    statusBar.textContent = "Erreur lors du déclenchement.";
    btn.disabled = false;
    btn.textContent = "↻ Mettre à jour";
  }
});

// --- Meta loaders ---
async function loadPlatforms() {
  try {
    const res = await fetch(`${API}/movies/meta/platforms`);
    const platforms = await res.json();
    const sel = document.getElementById("filter-platform");
    platforms.forEach(p => {
      const opt = document.createElement("option");
      opt.value = p; opt.textContent = p;
      sel.appendChild(opt);
    });
  } catch {}
}

async function loadGenres() {
  try {
    const res = await fetch(`${API}/movies/meta/genres`);
    const genres = await res.json();
    const sel = document.getElementById("filter-genre");
    genres.forEach(g => {
      const opt = document.createElement("option");
      opt.value = g; opt.textContent = g;
      sel.appendChild(opt);
    });
  } catch {}
}

// --- Utils ---
function formatDate(d) {
  if (!d) return "";
  const dt = new Date(d);
  return dt.toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
}

init();
