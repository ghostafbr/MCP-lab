"""
Infrastructure Layer – Flights product MCP tools.

Registers the `search_flights` tool in the ToolRegistry.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from travel_mcp.application.flights.dtos import SearchFlightsRequest
from travel_mcp.application.flights.use_cases import SearchFlightsUseCase
from travel_mcp.domain.flights.repositories import FlightRepositoryError
from travel_mcp.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)

# ─── Tool JSON schema ────────────────────────────────────────────────────────

_SEARCH_FLIGHTS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "origin": {
            "type": "string",
            "description": "Origin city or IATA code (e.g. 'Madrid', 'MAD')",
            "minLength": 2,
            "maxLength": 100,
        },
        "destination": {
            "type": "string",
            "description": "Destination city or IATA code (e.g. 'Cancún', 'CUN')",
            "minLength": 2,
            "maxLength": 100,
        },
        "departure_date": {
            "type": "string",
            "format": "date",
            "description": "Departure date in YYYY-MM-DD format",
        },
        "return_date": {
            "type": "string",
            "format": "date",
            "description": "Return date for round-trip flights (YYYY-MM-DD). Optional.",
        },
        "passengers": {
            "type": "integer",
            "minimum": 1,
            "maximum": 9,
            "description": "Number of passengers (1-9). Defaults to 1.",
        },
        "flight_class": {
            "type": "string",
            "enum": ["economy", "business", "first"],
            "description": "Desired service class. Optional (returns all classes if not specified).",
        },
    },
    "required": ["origin", "destination", "departure_date"],
}

_SEARCH_FLIGHTS_TOOL = Tool(
    name="search_flights",
    description=(
        "Search for available flights between an origin and a destination for the given date. "
        "Supports one-way or round-trip searches, filtering by service class, "
        "and specifying the number of passengers. "
        "Returns flights with airline, schedule, duration, total price and availability."
    ),
    inputSchema=_SEARCH_FLIGHTS_SCHEMA,
)


def register_flight_tools(registry: ToolRegistry, use_case: SearchFlightsUseCase) -> None:
    """
    Register the flights MCP tools in the registry.

    Args:
        registry: Centralized tool registry.
        use_case: Flight search use case, already built and injected.
    """

    async def _search_flights_handler(arguments: dict[str, Any]) -> list[TextContent]:
        """Handler for the search_flights tool."""
        try:
            request = SearchFlightsRequest(**arguments)
        except Exception as exc:
            logger.warning("Validation error in search_flights: %s", exc)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Invalid input parameters", "detail": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]

        try:
            response = await use_case.execute(request)
        except FlightRepositoryError as exc:
            logger.error("Flight repository error: %s", exc)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Error querying flight availability", "detail": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]
        except Exception as exc:
            logger.exception("Unexpected error in search_flights")
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Internal server error", "detail": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]

        return [TextContent(type="text", text=response.model_dump_json(indent=2))]

    registry.register(_SEARCH_FLIGHTS_TOOL, _search_flights_handler)
    logger.info("Tool 'search_flights' registered.")
