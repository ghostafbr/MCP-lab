"""
Domain Layer – Hotel domain business entities.

Immutable Pydantic v2 models representing the hotel availability domain.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ─── Value Objects ───────────────────────────────────────────────────────────


class Amenity(str, Enum):
    """Available hotel amenities."""

    WIFI = "wifi"
    POOL = "pool"
    GYM = "gym"
    PARKING = "parking"
    RESTAURANT = "restaurant"
    SPA = "spa"
    BAR = "bar"
    AIR_CONDITIONING = "air_conditioning"
    BREAKFAST_INCLUDED = "breakfast_included"
    PET_FRIENDLY = "pet_friendly"


# ─── Entities ────────────────────────────────────────────────────────────────


class Hotel(BaseModel):
    """Entity representing a hotel."""

    model_config = {"frozen": True}

    id: str = Field(..., description="Unique hotel identifier")
    name: str = Field(..., min_length=1, description="Hotel name")
    address: str = Field(..., description="Physical address")
    city: str = Field(..., description="City where the hotel is located")
    country: str = Field(..., description="Country where the hotel is located")
    stars: int = Field(..., ge=1, le=5, description="Star rating (1-5)")
    amenities: list[Amenity] = Field(default_factory=list, description="Available amenities")
    image_url: Optional[str] = Field(None, description="Representative image URL")


class HotelAvailability(BaseModel):
    """Entity representing hotel availability for a date range."""

    model_config = {"frozen": True}

    hotel: Hotel
    check_in: date = Field(..., description="Check-in date")
    check_out: date = Field(..., description="Check-out date")
    available_rooms: int = Field(..., ge=0, description="Number of available rooms")
    price_per_night: float = Field(..., gt=0, description="Price per night in USD")
    currency: str = Field(default="USD", description="ISO 4217 currency code")
