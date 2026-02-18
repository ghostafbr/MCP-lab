"""
Application Layer – Package product DTOs.

Pydantic v2 schemas for the travel package use case input and output.
A package combines hotels + flights + activities in a single coordinated search.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from travel_mcp.application.activities.dtos import ActivityAvailabilityResponse
from travel_mcp.application.hotels.dtos import HotelAvailabilityResponse
from travel_mcp.application.flights.dtos import FlightAvailabilityResponse


# ─── Request DTO ─────────────────────────────────────────────────────────────


class SearchPackageRequest(BaseModel):
    """Input schema for a complete travel package search."""

    origin: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Traveler's origin city for the flight (e.g. 'Madrid', 'Bogotá')",
    )
    destination: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Travel destination city (hotels and activities in this destination)",
    )
    check_in: date = Field(
        ...,
        description="Arrival date at destination / hotel check-in (YYYY-MM-DD)",
    )
    check_out: date = Field(
        ...,
        description="Departure date from destination / hotel check-out (YYYY-MM-DD)",
    )
    passengers: int = Field(
        default=1,
        ge=1,
        le=9,
        description="Number of passengers / travelers",
    )
    include_activities: bool = Field(
        default=True,
        description="Whether to include available activities at the destination",
    )

    @model_validator(mode="after")
    def validate_dates(self) -> "SearchPackageRequest":
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        return self


# ─── Response DTOs ───────────────────────────────────────────────────────────


class MinimumPriceSummary(BaseModel):
    """Minimum estimated package price combining the cheapest option in each category."""

    min_flight_price_per_person: Optional[float] = None
    min_hotel_price_per_night: Optional[float] = None
    nights: int
    min_estimated_package_price: float = Field(
        description="Sum of cheapest flight + cheapest hotel × nights (per passenger)"
    )
    currency: str = "USD"


class SearchPackageResponse(BaseModel):
    """Output schema for a complete travel package search."""

    origin: str
    destination: str
    check_in: date
    check_out: date
    nights: int
    passengers: int
    available_flights: list[FlightAvailabilityResponse]
    available_hotels: list[HotelAvailabilityResponse]
    available_activities: list[ActivityAvailabilityResponse]
    minimum_price: MinimumPriceSummary
    total_options: dict[str, int]
