"""
utils/schema_validator.py

Lightweight JSON schema validation using jsonschema.

Defining expected shapes as schemas (rather than inline assertions) makes
structural contracts explicit, reusable, and easy to update when the API
evolves.
"""

from jsonschema import validate, ValidationError


# ---------------------------------------------------------------------------
# Schemas — one dict per endpoint shape we want to enforce
# ---------------------------------------------------------------------------

MOVIE_DETAIL_SCHEMA = {
    "type": "object",
    "required": [
        "id", "title", "release_date", "overview",
        "genres", "runtime", "vote_average", "vote_count",
        "status", "popularity"
    ],
    "properties": {
        "id":           {"type": "integer"},
        "title":        {"type": "string"},
        "release_date": {"type": "string"},
        "overview":     {"type": "string"},
        "genres":       {"type": "array"},
        "runtime":      {"type": ["integer", "null"]},
        "vote_average": {"type": "number"},
        "vote_count":   {"type": "integer"},
        "status":       {"type": "string"},
        "popularity":   {"type": "number"},
    }
}

SEARCH_RESULTS_SCHEMA = {
    "type": "object",
    "required": ["page", "results", "total_pages", "total_results"],
    "properties": {
        "page":          {"type": "integer"},
        "results":       {"type": "array"},
        "total_pages":   {"type": "integer"},
        "total_results": {"type": "integer"},
    }
}

GENRE_LIST_SCHEMA = {
    "type": "object",
    "required": ["genres"],
    "properties": {
        "genres": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id", "name"],
                "properties": {
                    "id":   {"type": "integer"},
                    "name": {"type": "string"},
                }
            }
        }
    }
}

NOW_PLAYING_SCHEMA = {
    "type": "object",
    "required": ["results", "page", "total_pages", "total_results", "dates"],
    "properties": {
        "results":       {"type": "array"},
        "page":          {"type": "integer"},
        "total_pages":   {"type": "integer"},
        "total_results": {"type": "integer"},
        "dates": {
            "type": "object",
            "required": ["maximum", "minimum"],
        }
    }
}


# ---------------------------------------------------------------------------
# Validator helper
# ---------------------------------------------------------------------------

class SchemaValidator:
    """Thin wrapper around jsonschema.validate with friendlier error messages."""

    @staticmethod
    def validate(instance: dict, schema: dict) -> None:
        """
        Validate instance against schema.
        Raises AssertionError (not ValidationError) so pytest surfaces it
        in the same way as other assertion failures.
        """
        try:
            validate(instance=instance, schema=schema)
        except ValidationError as exc:
            raise AssertionError(
                f"JSON schema validation failed.\n"
                f"Path: {' -> '.join(str(p) for p in exc.absolute_path)}\n"
                f"Message: {exc.message}"
            ) from exc
