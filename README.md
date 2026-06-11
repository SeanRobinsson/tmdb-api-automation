# TMDB API Automated Test Suite

Automated API tests for [The Movie Database (TMDB)](https://www.themoviedb.org/) REST API using **Python + Pytest**.

---

## Project Structure

```
tmdb_api_tests/
├── client/
│   ├── __init__.py
│   └── tmdb_client.py       # Base HTTP client (session, auth, retries)
├── config/
│   ├── __init__.py
│   └── settings.py          # Environment-driven config (no hardcoding)
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Shared pytest fixtures
│   ├── test_movies.py       # Movie endpoint tests
│   ├── test_search.py       # Search endpoint tests
│   └── test_genres.py       # Genre endpoint tests
├── utils/
│   ├── __init__.py
│   ├── assertions.py        # Reusable assertion helpers
│   └── schema_validator.py  # JSON schema validation helpers
├── .env.example             # Template — copy to .env and add your key
├── pytest.ini               # Pytest config
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get a TMDB API Key
Sign up at https://www.themoviedb.org/settings/api (free).

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure your API key
```bash
cp .env.example .env
# Edit .env and set TMDB_API_KEY=your_key_here
```

### 4. Run the tests
```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run a specific test file
pytest tests/test_movies.py -v

# Run tests by marker
pytest -m "smoke" -v
pytest -m "negative" -v
```

---

## Test Coverage

| # | Test | Type | Endpoint |
|---|------|------|----------|
| 1 | Get movie details — valid ID | Happy path | `GET /movie/{id}` |
| 2 | Get movie details — invalid ID returns 404 | Negative | `GET /movie/{id}` |
| 3 | Get movie details — non-numeric ID returns 404 | Negative | `GET /movie/{id}` |
| 4 | Search movies — known title returns results | Happy path | `GET /search/movie` |
| 5 | Search movies — empty query returns empty results | Negative | `GET /search/movie` |
| 6 | Search movies — pagination (page 2) | Happy path | `GET /search/movie` |
| 7 | Search movies — query with special characters | Edge case | `GET /search/movie` |
| 8 | Get movie genre list — returns all expected genres | Happy path | `GET /genre/movie/list` |
| 9 | Get genre list — with language param | Happy path | `GET /genre/movie/list` |
| 10 | Get now playing movies — valid structure | Happy path | `GET /movie/now_playing` |
| 11 | Get now playing movies — page out of range | Negative | `GET /movie/now_playing` |
| 12 | Discover movies by genre filter | Happy path | `GET /discover/movie` |
| 13 | Request with invalid API key returns 401 | Negative | `GET /movie/{id}` |
| 14 | Get popular movies — sorted by popularity desc | Happy path | `GET /movie/popular` |

---

## Design Notes

- **No hardcoded config** — all environment values loaded via `python-dotenv`
- **OOP client layer** — `TMDBClient` encapsulates auth, base URL, and HTTP session
- **Reusable assertions** — `ResponseAssertions` and schema helpers prevent duplication
- **Pytest markers** — `smoke`, `negative`, `edge_case` allow targeted runs
- **Fixtures in conftest** — shared client and known-good IDs injected via dependency injection
