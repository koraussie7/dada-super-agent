# FastAPI OTT Media Site — Project Reference

## Complete File Tree

```
~/ott-project/                          # Project root
├── main.py                             # FastAPI entry + uvicorn runner
├── .env                                # TMDB_API_KEY, PORT, HOST, DEBUG
├── requirements.txt                    # Python dependencies
├── data/                               # SQLite DB auto-created here
└── app/
    ├── __init__.py
    ├── config.py                       # Environment variable loading
    ├── database.py                     # Async SQLAlchemy engine + session
    ├── models.py                       # CachedMovie, Genre ORM models
    ├── tmdb.py                         # TMDB API client (httpx.AsyncClient)
    ├── routers/
    │   ├── __init__.py
    │   └── main_routes.py              # All HTTP routes
    ├── templates/
    │   ├── base.html                   # Layout: header, sidebar, main, footer
    │   ├── index.html                  # Home: hero + 5 card rows
    │   ├── all.html                    # All programs: genre filter + grid
    │   ├── detail.html                 # Program detail: backdrop + info
    │   └── search.html                 # Search results
    └── static/
        ├── css/
        │   └── style.css               # Dark theme (Netflix-style)
        ├── js/
        │   └── main.js                 # Drag scroll, wheel scroll
        └── img/
            └── no-poster.svg           # Placeholder for missing posters
```

## Key Route Map

| Route | Template | Data Source |
|-------|----------|-------------|
| `GET /` | index.html | trending/all/week, movie/popular, tv/popular, movie/now_playing, movie/top_rated |
| `GET /all?genre=액션` | all.html | discover/{type}?with_genres={id} |
| `GET /detail/movie/123` | detail.html | movie/{id} |
| `GET /detail/tv/456` | detail.html | tv/{id} |
| `GET /search?q=matrix` | search.html | search/multi?query={q} |

## Template Variables Available in All Pages

- `request` — FastAPI Request object
- `tmdb` — TMDBClient instance (use `tmdb.get_image_url(path)` and `tmdb.get_backdrop_url(path)` for image URLs)
- `genres` — List of Korean genre names (from GENRES_KOREAN in main_routes.py)

## common TMDB API Errors

| Error | Likely Cause | Fix |
|-------|-------------|-----|
| 401 Unauthorized | Invalid API key | Check TMDB_API_KEY in .env |
| 404 Not Found | Invalid movie/TV ID | Item may have been removed from TMDB |
| Empty results | API rate limit | Wait 10s, retry; add page caching |
| ConnectionError | Network issue | Check server internet; TMDB may be blocked in some regions |
