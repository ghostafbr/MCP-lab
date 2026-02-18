"""
Punto de entrada principal – Raíz de Composición.

Aquí se ensamblan todas las capas de la arquitectura:

  1. Se carga la configuración.
  2. Se instancia un ToolRegistry vacío.
  3. Por cada producto habilitado, se crean repositorio + caso de uso
     y se registran sus herramientas en el registry.
  4. Se crea el servidor MCP con el registry completo.
  5. Se construye la app FastAPI con los transportes.
  6. Se lanza uvicorn.

Este módulo es el único lugar que conoce TODAS las implementaciones
concretas (Composition Root).
"""

from __future__ import annotations

import logging
import sys

import uvicorn

from hotel_mcp_server.config import settings
from hotel_mcp_server.infrastructure.delivery.app import create_app
from hotel_mcp_server.infrastructure.mcp.registry import ToolRegistry
from hotel_mcp_server.infrastructure.mcp.server import create_mcp_server
from hotel_mcp_server.infrastructure.mcp.tools.info_tools import register_info_tools


def _configure_logging() -> None:
    """Configura logging estructurado para la aplicación."""
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )


def main() -> None:
    """Punto de entrada de la aplicación."""
    _configure_logging()
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("  Travel MCP Server")
    logger.info("  Transporte: Streamable HTTP + SSE")
    logger.info("  Host: %s:%d", settings.host, settings.port)
    logger.info("=" * 60)

    # ── Registro centralizado de herramientas ─────────────────────────────
    registry = ToolRegistry()

    # ── Producto: Hoteles ─────────────────────────────────────────────────
    hotel_use_case = None
    if settings.hoteles_enabled:
        from hotel_mcp_server.application.hoteles.use_cases import SearchHotelsUseCase
        from hotel_mcp_server.infrastructure.mcp.tools.hoteles_tools import register_hotel_tools
        from hotel_mcp_server.infrastructure.repositories.hoteles.hotel_api_repository import (
            HttpHotelRepository,
            MockHotelRepository,
        )

        if settings.hoteles_use_mock:
            logger.info("Hoteles: usando MockHotelRepository")
            hotel_repo = MockHotelRepository()
        else:
            logger.info("Hoteles: usando HttpHotelRepository → %s", settings.hoteles_api_url)
            hotel_repo = HttpHotelRepository(
                base_url=settings.hoteles_api_url,
                api_key=settings.hoteles_api_key or None,
                timeout=settings.hoteles_api_timeout,
            )

        hotel_use_case = SearchHotelsUseCase(repository=hotel_repo)
        register_hotel_tools(registry, hotel_use_case)

    # ── Producto: Vuelos ──────────────────────────────────────────────────
    vuelo_use_case = None
    if settings.vuelos_enabled:
        from hotel_mcp_server.application.vuelos.use_cases import SearchVuelosUseCase
        from hotel_mcp_server.infrastructure.mcp.tools.vuelos_tools import register_vuelo_tools
        from hotel_mcp_server.infrastructure.repositories.vuelos.vuelo_api_repository import (
            MockVueloRepository,
        )

        logger.info("Vuelos: usando MockVueloRepository")
        vuelo_repo = MockVueloRepository()
        vuelo_use_case = SearchVuelosUseCase(repository=vuelo_repo)
        register_vuelo_tools(registry, vuelo_use_case)

    # ── Producto: Actividades ─────────────────────────────────────────────
    actividad_use_case = None
    if settings.actividades_enabled:
        from hotel_mcp_server.application.actividades.use_cases import SearchActividadesUseCase
        from hotel_mcp_server.infrastructure.mcp.tools.actividades_tools import register_actividad_tools
        from hotel_mcp_server.infrastructure.repositories.actividades.actividad_api_repository import (
            MockActividadRepository,
        )

        logger.info("Actividades: usando MockActividadRepository")
        actividad_repo = MockActividadRepository()
        actividad_use_case = SearchActividadesUseCase(repository=actividad_repo)
        register_actividad_tools(registry, actividad_use_case)

    # ── Paquetes (requiere los 3 productos habilitados) ───────────────────
    if hotel_use_case and vuelo_use_case and actividad_use_case:
        from hotel_mcp_server.application.paquetes.use_cases import SearchPaqueteUseCase
        from hotel_mcp_server.infrastructure.mcp.tools.paquetes_tools import register_paquete_tools

        paquete_use_case = SearchPaqueteUseCase(
            hotel_use_case=hotel_use_case,
            vuelo_use_case=vuelo_use_case,
            actividad_use_case=actividad_use_case,
        )
        register_paquete_tools(registry, paquete_use_case)

    # ── Herramientas de información y utilidad (siempre activas) ──────────
    register_info_tools(registry)

    logger.info(
        "Herramientas registradas: %s",
        [t.name for t in registry.list_tools()],
    )

    # ── Crear servidor MCP y app HTTP ─────────────────────────────────────
    mcp_server = create_mcp_server(registry)
    app = create_app(mcp_server)

    # ── Lanzar servidor HTTP ──────────────────────────────────────────────
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
