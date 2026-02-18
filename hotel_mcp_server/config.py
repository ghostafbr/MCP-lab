"""
Configuración central de la plataforma de viajes MCP.

Usa pydantic-settings para cargar variables de entorno con el prefijo TRAVEL_MCP_.
Cada producto puede habilitarse/deshabilitarse individualmente.

Migración desde versión anterior (HOTEL_MCP_*):
  HOTEL_MCP_HOST           → TRAVEL_MCP_HOST
  HOTEL_MCP_PORT           → TRAVEL_MCP_PORT
  HOTEL_MCP_LOG_LEVEL      → TRAVEL_MCP_LOG_LEVEL
  HOTEL_MCP_USE_MOCK       → TRAVEL_MCP_HOTELES_USE_MOCK
  HOTEL_MCP_API_BASE_URL   → TRAVEL_MCP_HOTELES_API_URL
  HOTEL_MCP_API_KEY        → TRAVEL_MCP_HOTELES_API_KEY
  HOTEL_MCP_API_TIMEOUT    → TRAVEL_MCP_HOTELES_API_TIMEOUT
"""

from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuración cargada desde variables de entorno o archivo .env."""

    model_config = {"env_prefix": "TRAVEL_MCP_", "env_file": ".env", "extra": "ignore"}

    # ── Servidor ──────────────────────────────────────────────────────────
    host: str = "127.0.0.1"
    port: int = 8000
    log_level: str = "INFO"

    # ── Productos habilitados ─────────────────────────────────────────────
    hoteles_enabled: bool = True
    vuelos_enabled: bool = True
    actividades_enabled: bool = True

    # ── Repositorio de Hoteles ────────────────────────────────────────────
    hoteles_use_mock: bool = True
    hoteles_api_url: str = "https://api.example.com"
    hoteles_api_key: str = ""
    hoteles_api_timeout: float = 30.0


settings = Settings()
