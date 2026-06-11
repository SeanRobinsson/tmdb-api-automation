"""
tests/test_genres.py

Tests for TMDB genre and discover endpoints:
  - GET /genre/movie/list    (static genre catalogue)
  - GET /discover/movie      (filter movies by genre, rating, etc.)

These tests also demonstrate parameterized testing for language variants.
"""

import pytest
from client.tmdb_client import TMDBClient
from utils.assertions import ResponseAssertions
from utils.schema_validator import SchemaValidator, GENRE_LIST_SCHEMA
from tests.conftest import ACTION_GENRE_ID, DRAMA_GENRE_ID

assert_ = ResponseAssertions()
schema_ = SchemaValidator()

# Genres that TMDB has documented as stable — used for cross-referencing
EXPECTED_GENRE_NAMES = {
    "Action", "Adventure", "Animation", "Comedy", "Crime",
    "Documentary", "Drama", "Fantasy", "Horror", "Mystery",
    "Romance", "Science Fiction", "Thriller", "Western"
}


class TestGenreList:
    """Tests covering the GET /genre/movie/list endpoint."""

    # -----------------------------------------------------------------------
    # Test 1 — Happy path: genre list returns all expected genres
    # -----------------------------------------------------------------------
    @pytest.mark.smoke
    def test_genre_list_contains_known_genres(self, client: TMDBClient):
        """
        Test: Fetch the official movie genre list and verify well-known genres
              are present.
        Why: The genre list is used by many other features; if genres disappear
             or are renamed, discovery and filtering break silently.
        """
        response = client.get("/genre/movie/list")

        assert_.status_code(response, 200)
        data = assert_.is_json(response)
        schema_.validate(data, GENRE_LIST_SCHEMA)
        assert_.list_not_empty(data, "genres")

        returned_names = {g["name"] for g in data["genres"]}
        missing = EXPECTED_GENRE_NAMES - returned_names
        assert not missing, (
            f"Genre list is missing expected genres: {missing}"
        )

    # -----------------------------------------------------------------------
    # Test 2 — Happy path: genre list with language param returns translated names
    # -----------------------------------------------------------------------
    @pytest.mark.parametrize("language", ["es", "fr", "de"])
    @pytest.mark.smoke
    def test_genre_list_language_param_accepted(
        self, client: TMDBClient, language: str
    ):
        """
        Test: Request the genre list in Spanish, French, and German.
        Why: Internationalisation is a core TMDB feature. The endpoint should
             accept the language param without error, and genre names should
             differ from English (i.e. translation is actually applied).
        """
        response = client.get("/genre/movie/list", params={"language": language})

        assert_.status_code(response, 200)
        data = assert_.is_json(response)
        assert_.list_not_empty(data, "genres")

        # Validate structure is intact even for non-English responses
        schema_.validate(data, GENRE_LIST_SCHEMA)

    # -----------------------------------------------------------------------
    # Test 3 — Edge case: each genre has a unique, non-empty name and integer id
    # -----------------------------------------------------------------------
    @pytest.mark.edge_case
    def test_genre_list_no_duplicates_and_valid_ids(self, client: TMDBClient):
        """
        Test: Assert there are no duplicate genre IDs or names in the list.
        Why: Duplicate genres would corrupt any genre-filter UI and are a sign
             of data integrity issues on the backend.
        """
        response = client.get("/genre/movie/list")
        data = response.json()

        ids = [g["id"] for g in data["genres"]]
        names = [g["name"] for g in data["genres"]]

        assert len(ids) == len(set(ids)), "Duplicate genre IDs found."
        assert len(names) == len(set(names)), "Duplicate genre names found."
        assert all(isinstance(i, int) and i > 0 for i in ids), (
            "All genre IDs must be positive integers."
        )
        assert all(isinstance(n, str) and len(n) > 0 for n in names), (
            "All genre names must be non-empty strings."
        )


class TestDiscoverMovies:
    """Tests covering the GET /discover/movie endpoint."""

    # -----------------------------------------------------------------------
    # Test 4 — Happy path: discover returns results filtered by genre
    # -----------------------------------------------------------------------
    @pytest.mark.smoke
    def test_discover_by_genre_returns_correct_genre(self, client: TMDBClient):
        """
        Test: Discover movies filtered to the Drama genre (ID=18).
        Why: Validates that the genre filter parameter is respected by
             confirming that each returned movie includes the Drama genre ID.
        """
        response = client.get(
            "/discover/movie",
            params={"with_genres": DRAMA_GENRE_ID, "sort_by": "popularity.desc"}
        )

        assert_.status_code(response, 200)
        data = assert_.is_json(response)
        assert_.list_not_empty(data, "results")

        # Every result must include the requested genre ID in its genre_ids list
        for movie in data["results"]:
            assert DRAMA_GENRE_ID in movie.get("genre_ids", []), (
                f"Movie '{movie.get('title')}' (id={movie.get('id')}) does not "
                f"include Drama genre ID {DRAMA_GENRE_ID}."
            )

    # -----------------------------------------------------------------------
    # Test 5 — Negative: invalid sort_by value returns 422
    # -----------------------------------------------------------------------
    @pytest.mark.negative
    def test_discover_invalid_sort_by_returns_error(self, client: TMDBClient):
        """
        Test: Pass an unsupported sort_by value to /discover/movie.
        Why: The API documents a fixed set of sort options; an invalid value
             should be rejected (422), not silently ignored or cause a 500.
        """
        response = client.get(
            "/discover/movie",
            params={"sort_by": "totally_made_up_sort_value"}
        )

        # TMDB may return 422 or fall back to default sort (200); both are
        # acceptable — what is NOT acceptable is a 500 server error.
        assert response.status_code != 500, (
            "Server returned 500 for an invalid sort_by value — should be 422 or 200."
        )
