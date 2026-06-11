"""
utils/assertions.py

Reusable assertion helpers.

Centralising common checks here means:
  1. Test files stay concise and readable.
  2. Changing an assertion rule (e.g. what counts as a valid status code)
     only requires editing one place.
  3. Failure messages are consistent and descriptive.
"""

import requests


class ResponseAssertions:
    """
    Static helper class for asserting HTTP response properties.

    All methods raise AssertionError with a descriptive message on failure,
    so pytest can surface them clearly in the test output.
    """

    @staticmethod
    def status_code(response: requests.Response, expected: int) -> None:
        """Assert the HTTP status code matches expected."""
        assert response.status_code == expected, (
            f"Expected HTTP {expected} but got {response.status_code}.\n"
            f"URL: {response.url}\n"
            f"Body: {response.text[:500]}"
        )

    @staticmethod
    def is_json(response: requests.Response) -> dict:
        """
        Assert the response body is valid JSON and return the parsed dict.
        Raises AssertionError if Content-Type is not JSON or parsing fails.
        """
        content_type = response.headers.get("Content-Type", "")
        assert "application/json" in content_type, (
            f"Expected JSON content-type, got: {content_type}"
        )
        try:
            return response.json()
        except ValueError as exc:
            raise AssertionError(
                f"Response body is not valid JSON.\nBody: {response.text[:500]}"
            ) from exc

    @staticmethod
    def has_keys(data: dict, *keys: str) -> None:
        """Assert all listed keys exist in the top-level dict."""
        missing = [k for k in keys if k not in data]
        assert not missing, (
            f"Response JSON is missing expected keys: {missing}\n"
            f"Actual keys: {list(data.keys())}"
        )

    @staticmethod
    def list_not_empty(data: dict, list_key: str) -> None:
        """Assert that a key in the response dict holds a non-empty list."""
        assert list_key in data, f"Key '{list_key}' not found in response."
        assert isinstance(data[list_key], list), (
            f"Expected '{list_key}' to be a list, got {type(data[list_key]).__name__}."
        )
        assert len(data[list_key]) > 0, f"Expected '{list_key}' to be non-empty."

    @staticmethod
    def field_equals(data: dict, key: str, expected_value) -> None:
        """Assert a specific field in the response matches an expected value."""
        actual = data.get(key)
        assert actual == expected_value, (
            f"Expected '{key}' to equal {expected_value!r}, got {actual!r}."
        )

    @staticmethod
    def field_type(data: dict, key: str, expected_type: type) -> None:
        """Assert a field exists and is of the expected Python type."""
        assert key in data, f"Key '{key}' not found in response."
        actual = data[key]
        assert isinstance(actual, expected_type), (
            f"Expected '{key}' to be {expected_type.__name__}, "
            f"got {type(actual).__name__} ({actual!r})."
        )

    @staticmethod
    def error_message_present(data: dict) -> None:
        """
        Assert the error response contains a status_message field.
        TMDB returns {"status_code": N, "status_message": "..."} for errors.
        """
        assert "status_message" in data, (
            f"Error response does not contain 'status_message'.\nBody: {data}"
        )
