# VOD Tracker

Site web qui scrape les dernières sorties VoD depuis JustWatch, Blu-ray.com et Releases.com.

## Stack

- **Backend** : FastAPI + SQLAlchemy + SQLite
- **Scraping** : httpx + BeautifulSoup + JustWatch GraphQL API
- **Enrichissement** : TMDB API (trailers, synopsis, affiches)
- **Scheduler** : APScheduler (toutes les 6h par défaut)
- **Frontend** : HTML/CSS/JS vanilla

## Démarrage rapide

### 1. Clé TMDB (gratuite)

Créer un compte sur https://www.themoviedb.org/ et récupérer une clé API.

### 2. Installation

```bash
cd vod-tracker/backend
pip install -r requirements.txt
```

### 3. Configuration

```bash
cp .env.example .env
# Éditer .env et renseigner TMDB_API_KEY
```

### 4. Lancer le backend

```bash
cd vod-tracker/backend
uvicorn main:app --reload
```

### 5. Ouvrir le frontend

Ouvrir `vod-tracker/frontend/index.html` dans un navigateur,  
ou le servir localement :

```bash
npx serve vod-tracker/frontend
```

- Frontend : http://localhost:3000
- API docs : http://localhost:8000/docs

La base de données SQLite `vod_tracker.db` est créée automatiquement dans `backend/` au premier démarrage.

## API Endpoints

| Méthode | Route | Description |
|---------|-------|-------------|
| GET | `/api/movies` | Liste paginée avec filtres |
| GET | `/api/movies/{id}` | Détail d'un film |
| POST | `/api/movies/scrape` | Déclencher un scrape manuel |
| GET | `/api/movies/meta/platforms` | Liste des plateformes disponibles |
| GET | `/api/movies/meta/genres` | Liste des genres disponibles |
| GET | `/health` | Health check |

### Paramètres de `/api/movies`

| Param | Type | Description |
|-------|------|-------------|
| `page` | int | Page (défaut: 1) |
| `per_page` | int | Résultats par page (max 100) |
| `search` | string | Recherche par titre |
| `platform` | string | Filtrer par plateforme |
| `genre` | string | Filtrer par genre |
| `from_date` | date | Date de sortie min (YYYY-MM-DD) |
| `to_date` | date | Date de sortie max (YYYY-MM-DD) |
| `sort` | string | `release_date` ou `title` |

## Sources de données

- **JustWatch** : API GraphQL non officielle — toutes les plateformes
- **Blu-ray.com** : Scraping HTML — sorties digitales à venir
- **Releases.com** : Scraping HTML — calendrier des sorties
- **TMDB** : Enrichissement (trailers YouTube, synopsis FR, affiches HD)

## Notes

- Le scraping se fait automatiquement toutes les 6h (configurable via `SCRAPE_INTERVAL_HOURS` dans `.env`)
- Les doublons entre sources sont fusionnés par titre
- Un scrape manuel est possible via le bouton "Mettre à jour" dans l'interface
