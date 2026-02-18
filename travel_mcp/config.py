"""
Central platform configuration.

Uses pydantic-settings to load environment variables with the TRAVEL_MCP_ prefix.
Each product can be enabled or disabled individually.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuration loaded from environment variables or .env file."""

    model_config = {"env_prefix": "TRAVEL_MCP_", "env_file": ".env", "extra": "ignore"}

    # ── Server ────────────────────────────────────────────────────────────────
    host: str = "127.0.0.1"
    port: int = 8000
    log_level: str = "INFO"

    # ── Enabled products ──────────────────────────────────────────────────────
    hotels_enabled: bool = True
    flights_enabled: bool = True
    activities_enabled: bool = True

    # ── Hotels repository ─────────────────────────────────────────────────────
    hotels_use_mock: bool = True
    hotels_api_url: str = "https://api.example.com"
    hotels_api_key: str = ""
    hotels_api_timeout: float = 30.0


settings = Settings()
