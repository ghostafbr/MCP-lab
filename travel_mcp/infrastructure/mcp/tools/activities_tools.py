"""
Infrastructure Layer – Activities product MCP tools.

Registers the `search_activities` tool in the ToolRegistry.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from travel_mcp.application.activities.dtos import SearchActivitiesRequest
from travel_mcp.application.activities.use_cases import SearchActivitiesUseCase
from travel_mcp.domain.activities.repositories import ActivityRepositoryError
from travel_mcp.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)

# ─── Tool JSON schema ────────────────────────────────────────────────────────

_SEARCH_ACTIVITIES_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "destination": {
            "type": "string",
            "description": "Destination city or region (e.g. 'Cancún', 'Bogotá', 'Lima')",
            "minLength": 2,
            "maxLength": 100,
        },
        "activity_date": {
            "type": "string",
            "format": "date",
            "description": "Activity date (YYYY-MM-DD)",
        },
        "category": {
            "type": "string",
            "enum": [
                "cultural_tour", "adventure", "gastronomy",
                "nature", "water_sports", "wellness",
            ],
            "description": "Filter by activity category. Optional.",
        },
        "max_price_per_person": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Maximum price per person in USD. Optional.",
        },
    },
    "required": ["destination", "activity_date"],
}

_SEARCH_ACTIVITIES_TOOL = Tool(
    name="search_activities",
    description=(
        "Search for available tourist activities and tours in a destination for a given date. "
        "Includes cultural tours, adventure, gastronomy, nature, water sports and wellness. "
        "Allows filtering by category and maximum price per person. "
        "Returns activities with description, duration, difficulty level, price and what's included."
    ),
    inputSchema=_SEARCH_ACTIVITIES_SCHEMA,
)


def register_activity_tools(
    registry: ToolRegistry, use_case: SearchActivitiesUseCase
) -> None:
    """
    Register the activities MCP tools in the registry.

    Args:
        registry: Centralized tool registry.
        use_case: Activity search use case, already built and injected.
    """

    async def _search_activities_handler(arguments: dict[str, Any]) -> list[TextContent]:
        """Handler for the search_activities tool."""
        try:
            request = SearchActivitiesRequest(**arguments)
        except Exception as exc:
            logger.warning("Validation error in search_activities: %s", exc)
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
        except ActivityRepositoryError as exc:
            logger.error("Activity repository error: %s", exc)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Error querying activities", "detail": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]
        except Exception as exc:
            logger.exception("Unexpected error in search_activities")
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

    registry.register(_SEARCH_ACTIVITIES_TOOL, _search_activities_handler)
    logger.info("Tool 'search_activities' registered.")
