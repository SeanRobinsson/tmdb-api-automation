"""
tests/test_movies.py

Tests for TMDB movie endpoints:
  - GET /movie/{movie_id}      (movie details)
  - GET /movie/now_playing     (currently in cinemas)
  - GET /movie/popular         (popularity-ranked list)

Covers happy-path structure, field validation, and negative/edge cases.
"""

import pytest
from client.tmdb_client import TMDBClient
from utils.assertions import ResponseAssertions
from utils.schema_validator import SchemaValidator, MOVIE_DETAIL_SCHEMA, NOW_PLAYING_SCHEMA

assert_ = ResponseAssertions()
schema_ = SchemaValidator()


# ===========================================================================
# Test class: Movie Details  GET /movie/{id}
# ===========================================================================

class TestMovieDetails:
    """Tests covering the /movie/{id} endpoint."""

    # -----------------------------------------------------------------------
    # Test 1 — Happy path: valid movie ID returns correct structure
    # -----------------------------------------------------------------------
    @pytest.mark.smoke
    def test_get_movie_details_valid_id(self, client: TMDBClient, known_movie_id: int):
        """
        Test: Fetch details for a known movie by its TMDB ID.
        Why: Verifies the core details endpoint is functional, returns HTTP 200,
             valid JSON, and a response shape that matches the documented schema.
        """
        response = client.get(f"/movie/{known_movie_id}")

        assert_.status_code(response, 200)
        data = assert_.is_json(response)

        # Validate against the full schema
        schema_.validate(data, MOVIE_DETAIL_SCHEMA)

        # Spot-check the specific movie we asked for
        assert_.field_equals(data, "id", known_movie_id)
        assert_.field_equals(data, "title", "The Shawshank Redemption")

    # -----------------------------------------------------------------------
    # Test 2 — Negative: non-existent movie ID returns 404
    # -----------------------------------------------------------------------
    @pytest.mark.negative
    def test_get_movie_details_nonexistent_id_returns_404(
        self, client: TMDBClient, nonexistent_movie_id: int
    ):
        """
        Test: Request details for an ID that does not exist in TMDB.
        Why: Confirms the API returns HTTP 404 (not 200 with empty data or 500)
             and includes an error message body, per TMDB error conventions.
        """
        response = client.get(f"/movie/{nonexistent_movie_id}")

        assert_.status_code(response, 404)
        data = assert_.is_json(response)
        assert_.error_message_present(data)

    # -----------------------------------------------------------------------
    # Test 3 — Negative: non-numeric ID returns 404
    # -----------------------------------------------------------------------
    @pytest.mark.negative
    def test_get_movie_details_string_id_returns_404(self, client: TMDBClient):
        """
        Test: Pass a non-numeric string as the movie ID.
        Why: Validates API robustness against malformed input in the path.
             TMDB should reject this cleanly (404) rather than crash (500).
        """
        response = client.get("/movie/not-a-valid-id")

        assert_.status_code(response, 404)

    # -----------------------------------------------------------------------
    # Test 4 — Negative: invalid API key returns 401
    # -----------------------------------------------------------------------
    @pytest.mark.negative
    def test_get_movie_details_invalid_api_key_returns_401(
        self, bad_key_client: TMDBClient, known_movie_id: int
    ):
        """
        Test: Use a deliberately invalid API key.
        Why: Ensures authentication failures return HTTP 401 with an error body,
             not a silent data leak or server error.
        """
        response = bad_key_client.get(f"/movie/{known_movie_id}")

        assert_.status_code(response, 401)
        data = assert_.is_json(response)
        assert_.error_message_present(data)

    # -----------------------------------------------------------------------
    # Test 5 — Happy path: response fields have expected data types
    # -----------------------------------------------------------------------
    @pytest.mark.smoke
    def test_get_movie_details_field_types(self, client: TMDBClient, known_movie_id: int):
        """
        Test: Verify numeric and string fields are the correct Python types.
        Why: Type drift (e.g. vote_average becoming a string) can silently break
             downstream consumers; catching it early is valuable.
        """
        response = client.get(f"/movie/{known_movie_id}")
        data = assert_.is_json(response)

        assert_.field_type(data, "id", int)
        assert_.field_type(data, "title", str)
        assert_.field_type(data, "vote_average", float)
        assert_.field_type(data, "vote_count", int)
        assert_.field_type(data, "popularity", float)
        assert_.field_type(data, "genres", list)


# ===========================================================================
# Test class: Now Playing  GET /movie/now_playing
# ===========================================================================

class TestNowPlaying:
    """Tests covering the /movie/now_playing endpoint."""

    # -----------------------------------------------------------------------
    # Test 6 — Happy path: now_playing returns a valid paginated list
    # -----------------------------------------------------------------------
    @pytest.mark.smoke
    def test_now_playing_returns_valid_structure(self, client: TMDBClient):
        """
        Test: Fetch the first page of movies currently in cinemas.
        Why: Verifies the endpoint is up, returns pagination metadata, a date
             range window, and at least one movie result.
        """
        response = client.get("/movie/now_playing", params={"region": "US"})

        assert_.status_code(response, 200)
        data = assert_.is_json(response)

        schema_.validate(data, NOW_PLAYING_SCHEMA)
        assert_.list_not_empty(data, "results")

        # Page 1 is always page 1
        assert_.field_equals(data, "page", 1)

        # Each result should have at minimum an id and a title
        first_result = data["results"][0]
        assert "id" in first_result, "Movie result missing 'id' field."
        assert "title" in first_result, "Movie result missing 'title' field."

    # -----------------------------------------------------------------------
    # Test 7 — Edge case: requesting a page beyond total_pages returns empty
    # -----------------------------------------------------------------------
    @pytest.mark.edge_case
    def test_now_playing_page_beyond_range_returns_empty_or_error(
        self, client: TMDBClient
    ):
        """
        Test: Request a page number far beyond what exists (e.g. page 99999).
        Why: Validates the API handles out-of-range pagination gracefully —
             either an empty results list or a 422 error, never a 500.
        """
        response = client.get("/movie/now_playing", params={"page": 99999})

        # TMDB returns 422 for out-of-range pages
        assert response.status_code in (200, 400, 422), (
            f"Expected 200, 400, or 422 for out-of-range page, got {response.status_code}"
        )
        if response.status_code == 200:
            data = response.json()
            # If 200, results should be empty
            assert data.get("results") == [], (
                "Expected empty results for out-of-range page."
            )


# ===========================================================================
# Test class: Popular Movies  GET /movie/popular
# ===========================================================================

class TestPopularMovies:
    """Tests covering the /movie/popular endpoint."""

    # -----------------------------------------------------------------------
    # Test 8 — Happy path: popular movies are sorted by popularity descending
    # -----------------------------------------------------------------------
    @pytest.mark.smoke
    def test_popular_movies_sorted_by_popularity_descending(self, client: TMDBClient):
        """
        Test: Fetch the popular movies list and verify sort order.
        Why: TMDB documents this list as popularity-descending; a regression
             here would indicate a backend ordering bug.
        """
        response = client.get("/movie/popular")

        assert_.status_code(response, 200)
        data = assert_.is_json(response)
        assert_.list_not_empty(data, "results")

        popularity_scores = [m["popularity"] for m in data["results"]]
        assert popularity_scores == sorted(popularity_scores, reverse=True), (
            "Popular movies are not sorted by popularity in descending order."
        )
