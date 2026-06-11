"""
config/settings.py

Centralised, environment-driven configuration.  All values are read from
environment variables (or a .env file via python-dotenv).  Nothing is
hardcoded here — changing environments only requires updating .env.
"""

import os
from dotenv import load_dotenv

# Load variables from .env if it exists; no-op if the file is absent
# (CI/CD pipelines typically inject env vars directly).
load_dotenv()


class Settings:
    """
    Single source of truth for runtime configuration.

    Usage:
        from config.settings import settings
        print(settings.base_url)
    """

    def __init__(self):
        self.api_key: str = self._require("TMDB_API_KEY")
        self.base_url: str = os.getenv(
            "TMDB_BASE_URL", "https://api.themoviedb.org/3"
        )
        self.timeout: int = int(os.getenv("TMDB_TIMEOUT", "10"))

    @staticmethod
    def _require(var_name: str) -> str:
        """Raise a clear error if a mandatory env variable is missing."""
        value = os.getenv(var_name)
        if not value:
            raise EnvironmentError(
                f"Required environment variable '{var_name}' is not set. "
                f"Copy .env.example to .env and add your TMDB API key."
            )
        return value


# Module-level singleton — import this everywhere
settings = Settings()
