"""
Application Layer – Activity product DTOs.

Pydantic v2 schemas for the activity search use case input and output.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field

from travel_mcp.domain.activities.entities import ActivityCategory, DifficultyLevel


# ─── Request DTO ─────────────────────────────────────────────────────────────


class SearchActivitiesRequest(BaseModel):
    """Input schema for tourist activity search."""

    destination: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Destination city or region",
        examples=["Cancún", "Bogotá", "Lima"],
    )
    activity_date: date = Field(
        ...,
        description="Activity date (YYYY-MM-DD)",
    )
    category: Optional[ActivityCategory] = Field(
        None,
        description=(
            "Filter by category: cultural_tour, adventure, gastronomy, "
            "nature, water_sports or wellness. Optional."
        ),
    )
    max_price_per_person: Optional[float] = Field(
        None,
        gt=0,
        description="Maximum price per person in USD. Optional.",
    )


# ─── Response DTOs ───────────────────────────────────────────────────────────


class ActivityAvailabilityResponse(BaseModel):
    """Representation of an available activity in the response."""

    activity_id: str
    name: str
    description: str
    city: str
    country: str
    category: str
    duration_hours: float
    difficulty: str
    languages: list[str]
    max_participants: int
    activity_date: date
    available_spots: int
    price_per_person: float
    currency: str
    includes: list[str]
    meeting_point: str


class SearchActivitiesResponse(BaseModel):
    """Output schema for activity search."""

    destination: str
    activity_date: date
    total_results: int
    activities: list[ActivityAvailabilityResponse]
