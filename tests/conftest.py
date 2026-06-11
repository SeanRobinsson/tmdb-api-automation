"""
tests/conftest.py

Shared pytest fixtures available to all test modules.

Using fixtures (rather than setup/teardown methods or module-level globals)
means each test explicitly declares what it needs, making dependencies
visible and tests easier to reason about independently.
"""

import pytest
from client.tmdb_client import TMDBClient


# ---------------------------------------------------------------------------
# Well-known test data constants
# ---------------------------------------------------------------------------

# "The Shawshank Redemption" — a stable, well-documented TMDB entry unlikely
# to be removed or significantly changed.
KNOWN_MOVIE_ID = 278

# A movie ID high enough to be virtually certain it does not exist.
NONEXISTENT_MOVIE_ID = 999_999_999

# Genre IDs sourced from the stable TMDB genre list endpoint.
DRAMA_GENRE_ID = 18
ACTION_GENRE_ID = 28


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def client() -> TMDBClient:
    """
    Session-scoped TMDB client.

    Creating one client per test session (rather than per test) reuses the
    underlying TCP connection pool, keeping tests fast without sacrificing
    isolation (each test gets its own response object).
    """
    tmdb = TMDBClient()
    yield tmdb
    tmdb.close()


@pytest.fixture(scope="session")
def bad_key_client() -> TMDBClient:
    """
    A client deliberately configured with an invalid API key.
    Used exclusively by negative authentication tests.
    """
    tmdb = TMDBClient(override_api_key="this_is_not_a_real_key_00000")
    yield tmdb
    tmdb.close()


@pytest.fixture(scope="session")
def known_movie_id() -> int:
    """Returns the TMDB ID for a stable, well-known movie."""
    return KNOWN_MOVIE_ID


@pytest.fixture(scope="session")
def nonexistent_movie_id() -> int:
    """Returns a TMDB movie ID that is virtually guaranteed not to exist."""
    return NONEXISTENT_MOVIE_ID
