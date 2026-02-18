"""
Application Layer – Flight product DTOs.

Pydantic v2 schemas for the flight search use case input and output.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from travel_mcp.domain.flights.entities import FlightClass


# ─── Request DTO ─────────────────────────────────────────────────────────────


class SearchFlightsRequest(BaseModel):
    """Input schema for flight search."""

    origin: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Origin city or IATA code (e.g. 'Madrid', 'MAD')",
        examples=["Madrid", "Bogotá", "MAD"],
    )
    destination: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Destination city or IATA code (e.g. 'Cancún', 'CUN')",
        examples=["Cancún", "Buenos Aires", "CUN"],
    )
    departure_date: date = Field(
        ...,
        description="Departure date (YYYY-MM-DD)",
    )
    return_date: Optional[date] = Field(
        None,
        description="Return date for round-trip flights (YYYY-MM-DD). Optional.",
    )
    passengers: int = Field(
        default=1,
        ge=1,
        le=9,
        description="Number of passengers (1-9)",
    )
    flight_class: Optional[FlightClass] = Field(
        None,
        description="Desired service class: economy, business or first. Optional.",
    )

    @model_validator(mode="after")
    def validate_dates(self) -> "SearchFlightsRequest":
        if self.return_date and self.return_date <= self.departure_date:
            raise ValueError("return_date must be after departure_date")
        return self


# ─── Response DTOs ───────────────────────────────────────────────────────────


class FlightAvailabilityResponse(BaseModel):
    """Representation of an available flight in the response."""

    flight_id: str
    flight_number: str
    airline: str
    origin: str
    origin_code: str
    destination: str
    destination_code: str
    departure_datetime: datetime
    arrival_datetime: datetime
    duration_minutes: int
    flight_type: str
    stops: list[str]
    flight_class: str
    available_seats: int
    price_per_person: float
    total_price: float = Field(description="Total price (price_per_person × passengers)")
    currency: str
    baggage_included: bool
    free_cancellation: bool


class SearchFlightsResponse(BaseModel):
    """Output schema for flight search."""

    origin: str
    destination: str
    departure_date: date
    return_date: Optional[date]
    passengers: int
    total_results: int
    flights: list[FlightAvailabilityResponse]
