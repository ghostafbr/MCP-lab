"""
Infrastructure Layer – Packages product MCP tools.

Registers the `search_travel_package` tool in the ToolRegistry.
This tool orchestrates flights + hotels + activities searches in a
single call, giving the AI model a complete view of the trip.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from travel_mcp.application.packages.dtos import SearchPackageRequest
from travel_mcp.application.packages.use_cases import SearchPackageUseCase
from travel_mcp.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)

# ─── Tool JSON schema ────────────────────────────────────────────────────────

_SEARCH_PACKAGE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "origin": {
            "type": "string",
            "description": "Traveler's origin city for the flight (e.g. 'Madrid', 'Bogotá')",
            "minLength": 2,
            "maxLength": 100,
        },
        "destination": {
            "type": "string",
            "description": "Travel destination city (e.g. 'Cancún', 'Lima', 'Buenos Aires')",
            "minLength": 2,
            "maxLength": 100,
        },
        "check_in": {
            "type": "string",
            "format": "date",
            "description": "Arrival date at destination / hotel check-in (YYYY-MM-DD)",
        },
        "check_out": {
            "type": "string",
            "format": "date",
            "description": "Departure date from destination / hotel check-out (YYYY-MM-DD)",
        },
        "passengers": {
            "type": "integer",
            "minimum": 1,
            "maximum": 9,
            "description": "Number of passengers. Defaults to 1.",
        },
        "include_activities": {
            "type": "boolean",
            "description": "Whether to include available activities in the results. Defaults to true.",
        },
    },
    "required": ["origin", "destination", "check_in", "check_out"],
}

_SEARCH_PACKAGE_TOOL = Tool(
    name="search_travel_package",
    description=(
        "Searches in parallel for flights, hotels and activities for a complete trip. "
        "Combines results in a single response with available flights, "
        "hotels at the destination, tourist activities and the minimum estimated package price. "
        "Ideal for planning a complete trip in a single query."
    ),
    inputSchema=_SEARCH_PACKAGE_SCHEMA,
)


def register_package_tools(registry: ToolRegistry, use_case: SearchPackageUseCase) -> None:
    """
    Register the packages MCP tool in the registry.

    Args:
        registry: Centralized tool registry.
        use_case: Package search use case, already built and injected.
    """

    async def _search_package_handler(arguments: dict[str, Any]) -> list[TextContent]:
        """Handler for the search_travel_package tool."""
        try:
            request = SearchPackageRequest(**arguments)
        except Exception as exc:
            logger.warning("Validation error in search_travel_package: %s", exc)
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
        except Exception as exc:
            logger.exception("Unexpected error in search_travel_package")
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

    registry.register(_SEARCH_PACKAGE_TOOL, _search_package_handler)
    logger.info("Tool 'search_travel_package' registered.")
