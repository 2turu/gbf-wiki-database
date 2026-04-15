from __future__ import annotations

import os
from dataclasses import dataclass


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return float(raw)


@dataclass(frozen=True)
class Settings:
    """Runtime settings (env-overridable)."""

    base_url: str = os.environ.get("GBF_WIKI_BASE_URL", "https://gbf.wiki").rstrip("/")
    api_path: str = os.environ.get("GBF_WIKI_API_PATH", "/api.php")
    # robots.txt asks for crawl-delay: 5 — default to that between API calls.
    request_delay_seconds: float = _env_float("GBF_WIKI_REQUEST_DELAY_SECONDS", 5.0)
    user_agent: str = os.environ.get(
        "GBF_WIKI_USER_AGENT",
        "gbf-wiki-database/0.1 (+https://github.com/your/repo; contact: your@email)",
    )
    timeout_seconds: float = _env_float("GBF_WIKI_TIMEOUT_SECONDS", 60.0)

    @property
    def api_url(self) -> str:
        return f"{self.base_url}{self.api_path}"


def load_settings() -> Settings:
    return Settings()
