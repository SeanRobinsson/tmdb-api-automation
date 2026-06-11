"""
client/tmdb_client.py

Base HTTP client for the TMDB API.

Design goals:
  - Encapsulates authentication so individual tests never touch the API key.
  - Reuses a single requests.Session for connection pooling.
  - Exposes thin get() / post() wrappers so tests read like plain English.
  - Allows an optional override_api_key to deliberately inject a bad key
    (used by negative auth tests).
"""

import requests
from config.settings import settings


class TMDBClient:
    """
    Low-level HTTP client for TMDB v3.

    All requests automatically include the API key as a query parameter.
    The session is kept alive for the lifetime of the client instance,
    which in practice means for the duration of a pytest session (via
    the shared fixture in conftest.py).
    """

    def __init__(self, override_api_key: str | None = None):
        """
        Args:
            override_api_key: When provided, this key is used instead of the
                              one in settings.  Pass an invalid string to test
                              401 error handling without touching real config.
        """
        self._base_url = settings.base_url
        self._api_key = override_api_key if override_api_key is not None else settings.api_key
        self._timeout = settings.timeout
        self._session = requests.Session()
        # Default headers sent with every request
        self._session.headers.update({"Accept": "application/json"})

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def get(self, endpoint: str, params: dict | None = None) -> requests.Response:
        """
        Perform a GET request against a TMDB endpoint.

        Args:
            endpoint: Path relative to the base URL, e.g. "/movie/550".
            params:   Additional query parameters.  api_key is injected
                      automatically — do not pass it here.

        Returns:
            The raw requests.Response so tests can inspect status, headers,
            and body without any hidden assertion magic.
        """
        url = f"{self._base_url}{endpoint}"
        query = self._inject_auth(params or {})
        response = self._session.get(url, params=query, timeout=self._timeout)
        return response

    def close(self):
        """Release the underlying TCP session."""
        self._session.close()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _inject_auth(self, params: dict) -> dict:
        """Return a copy of params with the api_key added."""
        return {**params, "api_key": self._api_key}
