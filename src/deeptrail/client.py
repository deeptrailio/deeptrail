"""Client for DeepTrail's public investigation API."""

from collections.abc import Iterator
from contextlib import contextmanager
import json
import os
import re
from typing import Any

import httpx


API_BASE_URL = "https://deeptrail.io/api/v1"
INVESTIGATIONS = "/investigations"


class DeepTrailError(Exception):
    """The request failed or DeepTrail returned an unexpected response."""


class APIError(DeepTrailError):
    """An unsuccessful HTTP response, with metadata for recovery."""

    def __init__(self, response: httpx.Response) -> None:
        self.status_code = response.status_code
        self.retry_after = response.headers.get("Retry-After")
        self.request_id = response.headers.get("X-Request-ID")
        self.code: str | None = None
        try:
            payload = response.json()
        except ValueError:
            payload = None
        error = payload.get("error") if isinstance(payload, dict) else None
        if isinstance(error, dict) and isinstance(error.get("code"), str):
            self.code = error["code"]
        messages = {
            400: "Check the request inputs.",
            401: "Check that DEEPTRAIL_API_KEY is valid and active.",
            402: "The account has insufficient credits.",
            403: "Check the account's access and restrictions.",
            404: "The investigation is unavailable or has expired.",
            409: "Reuse the original input and depth for this idempotency key.",
            410: "The investigation associated with this idempotency key has expired.",
            422: "Check the investigation clue and supply more context if needed.",
            429: "The request was rate limited.",
        }
        message = f"DeepTrail returned HTTP {self.status_code}."
        if self.status_code in messages:
            message += f" {messages[self.status_code]}"
        if self.status_code == 429 and self.retry_after and re.fullmatch(r"[0-9]{1,10}", self.retry_after):
            message += f" Retry after {self.retry_after} seconds."
        super().__init__(message)


def _header_value(value: str, name: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[!-~](?:[ -~]*[!-~])?", value):
        raise ValueError(f"{name} must be a nonblank ASCII value without surrounding whitespace.")
    return value


def _investigation_path(investigation_id: str) -> str:
    if not isinstance(investigation_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", investigation_id):
        raise ValueError("Provide an investigation ID from the admission receipt.")
    return f"{INVESTIGATIONS}/{investigation_id}"


def _data(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
        raise DeepTrailError("DeepTrail returned an invalid data envelope.")
    return payload["data"]


class DeepTrail:
    """Submit durable jobs and retrieve their status, results, and progress."""

    def __init__(self, api_key: str | None = None, *, timeout: float = 30.0) -> None:
        key = api_key if api_key is not None else os.getenv("DEEPTRAIL_API_KEY", "")
        if not key.strip():
            raise ValueError("Provide api_key or set DEEPTRAIL_API_KEY.")
        self._api_key = _header_value(key.strip(), "API key")
        self._timeout = timeout

    def check_queue(self) -> dict[str, Any]:
        """Return current queue availability without spending credits."""
        result = self._json_request("GET", "/queue", 200)
        if not isinstance(result, dict) or result.get("status") not in ("accepting", "busy"):
            raise DeepTrailError("DeepTrail returned an invalid queue status.")
        return result

    def create_investigation(self, input: str, depth: int, *, idempotency_key: str) -> dict[str, Any]:
        """Return the admission receipt. Save and reuse the exact inputs for retries."""
        if not isinstance(input, str) or not input.strip():
            raise ValueError("Provide a nonblank investigation clue.")
        try:
            units = len(input.encode("utf-16-le")) // 2
        except UnicodeEncodeError:
            raise ValueError("The investigation clue must contain valid Unicode.") from None
        if units > 2000:
            raise ValueError("The investigation clue must be at most 2,000 UTF-16 code units.")
        if type(depth) is not int or not 1 <= depth <= 20:
            raise ValueError("Depth must be an integer from 1 to 20.")
        key = _header_value(idempotency_key, "Idempotency key")
        receipt = _data(self._json_request(
            "POST", INVESTIGATIONS, 202, json={"input": input, "depth": depth},
            headers={"Idempotency-Key": key},
        ))
        try:
            _investigation_path(receipt.get("investigationId"))
        except ValueError:
            raise DeepTrailError("DeepTrail returned an invalid admission receipt.") from None
        return receipt

    def get_investigation(self, investigation_id: str) -> dict[str, Any]:
        """Return job status and any result, including partial results on failure."""
        return _data(self._json_request("GET", _investigation_path(investigation_id), 200))

    @contextmanager
    def stream_events(
        self, investigation_id: str, *, last_event_id: str | None = None,
    ) -> Iterator[Iterator[dict[str, Any]]]:
        """Open one SSE connection. Resume with the last received ID after EOF."""
        path = f"{_investigation_path(investigation_id)}/events"
        headers = {"Accept": "text/event-stream"}
        if last_event_id is not None:
            headers["Last-Event-ID"] = _header_value(last_event_id, "Last event ID")
        with self._request("GET", path, 200, headers=headers) as response:
            content_type = response.headers.get("Content-Type", "").partition(";")[0]
            if content_type.strip().lower() != "text/event-stream":
                raise DeepTrailError("DeepTrail did not return an event stream.")
            response.encoding = "utf-8-sig"
            yield self._events(response)

    def _json_request(self, method: str, path: str, status: int, **kwargs: Any) -> Any:
        with self._request(method, path, status, **kwargs) as response:
            try:
                return json.loads(response.read())
            except ValueError:
                raise DeepTrailError("DeepTrail returned invalid JSON.") from None

    @contextmanager
    def _request(
        self, method: str, path: str, status: int, *, headers: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> Iterator[httpx.Response]:
        request_headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
            "User-Agent": "DeepTrail-API-Client/Python",
        }
        request_headers.update(headers or {})
        try:
            with httpx.stream(
                method, f"{API_BASE_URL}{path}", headers=request_headers,
                timeout=self._timeout, follow_redirects=False, **kwargs,
            ) as response:
                if response.status_code != status:
                    response.read()
                    raise APIError(response)
                yield response
        except httpx.RequestError:
            raise DeepTrailError("Could not reach DeepTrail or read its response.") from None

    @staticmethod
    def _events(response: httpx.Response) -> Iterator[dict[str, Any]]:
        event_id = ""
        event_type = "message"
        lines = []
        for line in response.iter_lines():
            if not line:
                if lines:
                    try:
                        payload = json.loads("\n".join(lines))
                    except ValueError:
                        raise DeepTrailError("DeepTrail returned an invalid event.") from None
                    yield {"id": event_id, "event": event_type, "data": _data(payload)}
                event_type = "message"
                lines.clear()
                continue
            field, _, value = line.partition(":")
            value = value.removeprefix(" ")
            if field == "data":
                lines.append(value)
            elif field == "id" and "\0" not in value:
                event_id = value
            elif field == "event":
                event_type = value or "message"
