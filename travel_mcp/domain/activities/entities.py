"""
Domain Layer – Activity domain business entities.

Immutable Pydantic v2 models representing tourist activities and tours.
"""

from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


# ─── Value Objects ───────────────────────────────────────────────────────────


class ActivityCategory(str, Enum):
    """Tourist activity categories."""

    CULTURAL_TOUR = "cultural_tour"
    ADVENTURE = "adventure"
    GASTRONOMY = "gastronomy"
    NATURE = "nature"
    WATER_SPORTS = "water_sports"
    WELLNESS = "wellness"


class DifficultyLevel(str, Enum):
    """Physical difficulty level of the activity."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ─── Entities ────────────────────────────────────────────────────────────────


class Activity(BaseModel):
    """Entity representing a tourist activity or tour."""

    model_config = {"frozen": True}

    id: str = Field(..., description="Unique activity identifier")
    name: str = Field(..., min_length=1, description="Activity name")
    description: str = Field(..., description="Detailed activity description")
    city: str = Field(..., description="City where the activity takes place")
    country: str = Field(..., description="Country where the activity takes place")
    category: ActivityCategory = Field(..., description="Activity category")
    duration_hours: float = Field(..., gt=0, description="Approximate duration in hours")
    difficulty: DifficultyLevel = Field(
        default=DifficultyLevel.LOW, description="Physical difficulty level"
    )
    languages: list[str] = Field(
        default_factory=list, description="Languages in which the activity is offered"
    )
    min_participants: int = Field(default=1, ge=1, description="Minimum required participants")
    max_participants: int = Field(..., ge=1, description="Maximum allowed participants")


class ActivityAvailability(BaseModel):
    """Availability of an activity on a specific date."""

    model_config = {"frozen": True}

    activity: Activity
    activity_date: date = Field(..., description="Activity date")
    available_spots: int = Field(..., ge=0, description="Available spots for that date")
    price_per_person: float = Field(..., gt=0, description="Price per participant")
    currency: str = Field(default="USD", description="ISO 4217 currency code")
    includes: list[str] = Field(
        default_factory=list,
        description="What is included: guide, transport, equipment, food, etc.",
    )
    meeting_point: str = Field(
        default="", description="Departure location or meeting point"
    )
