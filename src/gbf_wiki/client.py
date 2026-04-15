from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from gbf_wiki.config import Settings, load_settings


class WikiClient:
    """HTTP client for api.php with spacing between requests.

    Uses :mod:`urllib` instead of httpx/requests because gbf.wiki sits behind
    Cloudflare; some third-party clients receive an interactive challenge (403)
    while stdlib requests with a normal User-Agent succeed.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self._last_request_end: float | None = None

    def close(self) -> None:
        return

    def __enter__(self) -> WikiClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _throttle(self) -> None:
        delay = self.settings.request_delay_seconds
        if delay <= 0:
            return
        if self._last_request_end is None:
            return
        elapsed = time.monotonic() - self._last_request_end
        remaining = delay - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def get_json(self, params: dict[str, Any]) -> dict[str, Any]:
        self._throttle()
        query = urllib.parse.urlencode(params)
        url = f"{self.settings.api_url}?{query}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": self.settings.user_agent},
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.settings.timeout_seconds) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            self._last_request_end = time.monotonic()
            raise RuntimeError(f"HTTP {e.code} for {url}: {body[:800]}") from e

        self._last_request_end = time.monotonic()
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise TypeError(f"Expected JSON object, got {type(data).__name__}")
        return data
