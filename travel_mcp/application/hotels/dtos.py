"""
Application Layer – Hotel product DTOs.

Pydantic v2 schemas for the hotel search use case input and output.
Decouples external data representation from domain entities.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from travel_mcp.domain.hotels.entities import Amenity


# ─── Request DTO ─────────────────────────────────────────────────────────────


class SearchHotelsRequest(BaseModel):
    """Input schema for hotel search."""

    destination: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Destination city or region",
        examples=["Cancún", "Madrid", "Buenos Aires"],
    )
    check_in: date = Field(
        ...,
        description="Check-in date (YYYY-MM-DD)",
    )
    check_out: date = Field(
        ...,
        description="Check-out date (YYYY-MM-DD)",
    )
    stars: Optional[int] = Field(
        None,
        ge=1,
        le=5,
        description="Filter by star rating (1-5)",
    )
    amenities: Optional[list[Amenity]] = Field(
        None,
        description="Filter by desired amenities",
    )

    @model_validator(mode="after")
    def validate_dates(self) -> "SearchHotelsRequest":
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        return self


# ─── Response DTOs ───────────────────────────────────────────────────────────


class HotelAvailabilityResponse(BaseModel):
    """Representation of an available hotel in the response."""

    hotel_id: str
    name: str
    city: str
    country: str
    stars: int
    amenities: list[str]
    check_in: date
    check_out: date
    available_rooms: int
    price_per_night: float
    currency: str
    total_price: float = Field(description="Estimated total stay price")


class SearchHotelsResponse(BaseModel):
    """Output schema for hotel search."""

    destination: str
    total_results: int
    hotels: list[HotelAvailabilityResponse]
