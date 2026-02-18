"""
Infrastructure Layer – Hotels product MCP tools.

Registers the `search_hotels` tool in the ToolRegistry.
Acts as an adapter between the MCP protocol and the hotel search use case.

Principles applied:
  - SRP: this module only registers and maps the hotels tool.
  - DIP: receives the already-built use case (injected from main.py).
  - OCP: adding tools does not require modifying this module.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from travel_mcp.application.hotels.dtos import SearchHotelsRequest
from travel_mcp.application.hotels.use_cases import SearchHotelsUseCase
from travel_mcp.domain.hotels.repositories import HotelRepositoryError
from travel_mcp.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)

# ─── Tool JSON schema ────────────────────────────────────────────────────────

_SEARCH_HOTELS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "destination": {
            "type": "string",
            "description": "Destination city or region (e.g. 'Cancún', 'Madrid')",
            "minLength": 2,
            "maxLength": 100,
        },
        "check_in": {
            "type": "string",
            "format": "date",
            "description": "Check-in date in YYYY-MM-DD format",
        },
        "check_out": {
            "type": "string",
            "format": "date",
            "description": "Check-out date in YYYY-MM-DD format",
        },
        "stars": {
            "type": "integer",
            "minimum": 1,
            "maximum": 5,
            "description": "Filter by star rating (1-5). Optional.",
        },
        "amenities": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": [
                    "wifi", "pool", "gym", "parking",
                    "restaurant", "spa", "bar", "air_conditioning",
                    "breakfast_included", "pet_friendly",
                ],
            },
            "description": "List of desired amenities. Optional.",
        },
    },
    "required": ["destination", "check_in", "check_out"],
}

_SEARCH_HOTELS_TOOL = Tool(
    name="search_hotels",
    description=(
        "Search for available hotels in a destination for the specified dates. "
        "Allows filtering by star rating and amenities. "
        "Returns a list of hotels with prices, availability and details."
    ),
    inputSchema=_SEARCH_HOTELS_SCHEMA,
)


def register_hotel_tools(registry: ToolRegistry, use_case: SearchHotelsUseCase) -> None:
    """
    Register the hotels MCP tools in the registry.

    Args:
        registry: Centralized tool registry.
        use_case: Hotel search use case, already built and injected.
    """

    async def _search_hotels_handler(arguments: dict[str, Any]) -> list[TextContent]:
        """Handler for the search_hotels tool."""
        try:
            request = SearchHotelsRequest(**arguments)
        except Exception as exc:
            logger.warning("Validation error in search_hotels: %s", exc)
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
        except HotelRepositoryError as exc:
            logger.error("Hotel repository error: %s", exc)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Error querying hotel availability", "detail": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]
        except Exception as exc:
            logger.exception("Unexpected error in search_hotels")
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

    registry.register(_SEARCH_HOTELS_TOOL, _search_hotels_handler)
    logger.info("Tool 'search_hotels' registered.")
