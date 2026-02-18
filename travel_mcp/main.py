"""
Main entry point – Composition Root.

All architecture layers are assembled here:

  1. Configuration is loaded.
  2. An empty ToolRegistry is instantiated.
  3. For each enabled product, a repository + use case is created
     and its tools are registered in the registry.
  4. The MCP server is created with the complete registry.
  5. The FastAPI app is built with the transport.
  6. uvicorn is launched.

This module is the only place that knows ALL concrete implementations
(Composition Root).
"""

from __future__ import annotations

import logging
import sys

import uvicorn

from travel_mcp.config import settings
from travel_mcp.infrastructure.delivery.app import create_app
from travel_mcp.infrastructure.mcp.registry import ToolRegistry
from travel_mcp.infrastructure.mcp.server import create_mcp_server
from travel_mcp.infrastructure.mcp.tools.info_tools import register_info_tools


def _configure_logging() -> None:
    """Configure structured logging for the application."""
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )


def main() -> None:
    """Application entry point."""
    _configure_logging()
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("  Travel MCP Platform")
    logger.info("  Transport: Streamable HTTP")
    logger.info("  Host: %s:%d", settings.host, settings.port)
    logger.info("=" * 60)

    # ── Centralized tool registry ──────────────────────────────────────────
    registry = ToolRegistry()

    # ── Product: Hotels ────────────────────────────────────────────────────
    hotel_use_case = None
    if settings.hotels_enabled:
        from travel_mcp.application.hotels.use_cases import SearchHotelsUseCase
        from travel_mcp.infrastructure.mcp.tools.hotels_tools import register_hotel_tools
        from travel_mcp.infrastructure.repositories.hotels.hotel_api_repository import (
            HttpHotelRepository,
            MockHotelRepository,
        )

        if settings.hotels_use_mock:
            logger.info("Hotels: using MockHotelRepository")
            hotel_repo = MockHotelRepository()
        else:
            logger.info("Hotels: using HttpHotelRepository → %s", settings.hotels_api_url)
            hotel_repo = HttpHotelRepository(
                base_url=settings.hotels_api_url,
                api_key=settings.hotels_api_key or None,
                timeout=settings.hotels_api_timeout,
            )

        hotel_use_case = SearchHotelsUseCase(repository=hotel_repo)
        register_hotel_tools(registry, hotel_use_case)

    # ── Product: Flights ───────────────────────────────────────────────────
    flight_use_case = None
    if settings.flights_enabled:
        from travel_mcp.application.flights.use_cases import SearchFlightsUseCase
        from travel_mcp.infrastructure.mcp.tools.flights_tools import register_flight_tools
        from travel_mcp.infrastructure.repositories.flights.flight_api_repository import (
            MockFlightRepository,
        )

        logger.info("Flights: using MockFlightRepository")
        flight_repo = MockFlightRepository()
        flight_use_case = SearchFlightsUseCase(repository=flight_repo)
        register_flight_tools(registry, flight_use_case)

    # ── Product: Activities ────────────────────────────────────────────────
    activity_use_case = None
    if settings.activities_enabled:
        from travel_mcp.application.activities.use_cases import SearchActivitiesUseCase
        from travel_mcp.infrastructure.mcp.tools.activities_tools import register_activity_tools
        from travel_mcp.infrastructure.repositories.activities.activity_api_repository import (
            MockActivityRepository,
        )

        logger.info("Activities: using MockActivityRepository")
        activity_repo = MockActivityRepository()
        activity_use_case = SearchActivitiesUseCase(repository=activity_repo)
        register_activity_tools(registry, activity_use_case)

    # ── Packages (requires all 3 products enabled) ─────────────────────────
    if hotel_use_case and flight_use_case and activity_use_case:
        from travel_mcp.application.packages.use_cases import SearchPackageUseCase
        from travel_mcp.infrastructure.mcp.tools.packages_tools import register_package_tools

        package_use_case = SearchPackageUseCase(
            hotel_use_case=hotel_use_case,
            flight_use_case=flight_use_case,
            activity_use_case=activity_use_case,
        )
        register_package_tools(registry, package_use_case)

    # ── Information and utility tools (always active) ──────────────────────
    register_info_tools(registry)

    logger.info(
        "Registered tools: %s",
        [t.name for t in registry.list_tools()],
    )

    # ── Create MCP server and HTTP app ─────────────────────────────────────
    mcp_server = create_mcp_server(registry)
    app = create_app(mcp_server)

    # ── Launch HTTP server ─────────────────────────────────────────────────
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
