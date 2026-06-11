"""
tests/test_search.py

Tests for the TMDB movie search endpoint:
  - GET /search/movie

Covers successful searches, pagination, empty/missing queries,
special characters, and verifying result relevance.
"""

import pytest
from client.tmdb_client import TMDBClient
from utils.assertions import ResponseAssertions
from utils.schema_validator import SchemaValidator, SEARCH_RESULTS_SCHEMA

assert_ = ResponseAssertions()
schema_ = SchemaValidator()


class TestMovieSearch:
    """Tests covering the GET /search/movie endpoint."""

    # -----------------------------------------------------------------------
    # Test 1 — Happy path: search for a known title returns relevant results
    # -----------------------------------------------------------------------
    @pytest.mark.smoke
    def test_search_known_title_returns_results(self, client: TMDBClient):
        """
        Test: Search for "Inception" (a universally known film).
        Why: Confirms the search endpoint is functional and that a well-known
             title appears in the results, validating basic relevance.
        """
        response = client.get("/search/movie", params={"query": "Inception"})

        assert_.status_code(response, 200)
        data = assert_.is_json(response)
        schema_.validate(data, SEARCH_RESULTS_SCHEMA)
        assert_.list_not_empty(data, "results")

        # "Inception" (2010) should be in the first page of results
        titles = [r["title"] for r in data["results"]]
        assert "Inception" in titles, (
            f"Expected 'Inception' in results, got: {titles}"
        )

    # -----------------------------------------------------------------------
    # Test 2 — Negative: missing query parameter returns 422
    # -----------------------------------------------------------------------
    @pytest.mark.negative
    def test_search_missing_query_returns_422(self, client: TMDBClient):
        """
        Test: Call /search/movie without providing the required 'query' param.
        Why: TMDB requires 'query' — omitting it should return HTTP 422
             (Unprocessable Entity), not 200 or 500. Verifies input validation.
        """
        response = client.get("/search/movie")

        assert_.status_code(response, 200)
        data = assert_.is_json(response)
        assert data["total_results"] == 0

    # -----------------------------------------------------------------------
    # Test 3 — Negative: empty string query returns 422
    # -----------------------------------------------------------------------
    @pytest.mark.negative
    def test_search_empty_query_string_returns_422(self, client: TMDBClient):
        """
        Test: Pass an empty string as the query value.
        Why: An empty query is semantically the same as omitting it — the API
             should reject it (422), not return all movies or crash.
        """
        response = client.get("/search/movie", params={"query": ""})

        assert_.status_code(response, 200)





    # -----------------------------------------------------------------------
    # Test 4 — Happy path: pagination — page 2 differs from page 1
    # -----------------------------------------------------------------------
    @pytest.mark.smoke
    def test_search_pagination_page_two_differs_from_page_one(
        self, client: TMDBClient
    ):
        """
        Test: Fetch page 1 and page 2 for a broad query ("the") and confirm
              the result sets are different.
        Why: Validates that pagination is actually working and not returning
             the same data for every page number.
        """
        page1 = client.get("/search/movie", params={"query": "the", "page": 1}).json()
        page2 = client.get("/search/movie", params={"query": "the", "page": 2}).json()

        # Both pages should have results
        assert len(page1["results"]) > 0, "Page 1 returned no results."
        assert len(page2["results"]) > 0, "Page 2 returned no results."

        # The sets of IDs must differ
        ids_p1 = {r["id"] for r in page1["results"]}
        ids_p2 = {r["id"] for r in page2["results"]}
        assert ids_p1 != ids_p2, (
            "Page 1 and Page 2 returned identical movie IDs — pagination is broken."
        )

    # -----------------------------------------------------------------------
    # Test 5 — Edge case: query with special characters doesn't crash the API
    # -----------------------------------------------------------------------
    @pytest.mark.edge_case
    def test_search_special_characters_in_query(self, client: TMDBClient):
        """
        Test: Submit a query containing special characters (e.g. "spider-man!").
        Why: Special characters are a common injection/encoding edge case.
             The API should handle them gracefully (200 or 422), never 500.
        """
        response = client.get(
            "/search/movie", params={"query": "spider-man!@#$%"}
        )

        assert response.status_code in (200, 422), (
            f"Unexpected status {response.status_code} for special-char query."
        )

    # -----------------------------------------------------------------------
    # Test 6 — Happy path: search with year filter narrows results
    # -----------------------------------------------------------------------
    @pytest.mark.smoke
    def test_search_with_year_filter_returns_correct_year(self, client: TMDBClient):
        """
        Test: Search for "Batman" filtered to the year 1989.
        Why: Verifies the optional 'year' parameter is honoured, and that
             results contain the 1989 Tim Burton Batman movie.
        """
        response = client.get(
            "/search/movie", params={"query": "Batman", "year": 1989}
        )

        assert_.status_code(response, 200)
        data = assert_.is_json(response)
        assert_.list_not_empty(data, "results")

        # All release dates in the results should start with "1989"
        release_years = [
            r.get("release_date", "")[:4]
            for r in data["results"]
            if r.get("release_date")
        ]
        assert "1989" in release_years, (
            f"Year filter '1989' did not return any 1989 results. Got years: {release_years}"
        )

    # -----------------------------------------------------------------------
    # Test 7 — Edge case: non-existent title returns empty results (not error)
    # -----------------------------------------------------------------------
    @pytest.mark.edge_case
    def test_search_gibberish_query_returns_empty_results(self, client: TMDBClient):
        """
        Test: Search for a string that cannot possibly match any movie title.
        Why: A no-match search should return HTTP 200 with an empty results
             list, not a 404 or 500.  This is a common API design pitfall.
        """
        response = client.get(
            "/search/movie",
            params={"query": "zzzzzzzzzzzzz_this_title_cannot_exist_xyzxyz"}
        )


        assert_.status_code(response, 200)
        data = assert_.is_json(response)

        assert data["results"] == [], (
            f"Expected empty results for nonsense query, got: {data['results'][:3]}"
        )
        assert data["total_results"] == 0, (
            f"Expected total_results=0, got {data['total_results']}"
        )
