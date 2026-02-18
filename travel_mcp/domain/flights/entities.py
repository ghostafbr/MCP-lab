"""
Domain Layer – Flight domain business entities.

Immutable Pydantic v2 models representing commercial flight availability.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ─── Value Objects ───────────────────────────────────────────────────────────


class FlightClass(str, Enum):
    """Flight service class."""

    ECONOMY = "economy"
    BUSINESS = "business"
    FIRST = "first"


class FlightType(str, Enum):
    """Operational flight type."""

    DIRECT = "direct"
    CONNECTING = "connecting"


# ─── Entities ────────────────────────────────────────────────────────────────


class Flight(BaseModel):
    """Entity representing a commercial flight."""

    model_config = {"frozen": True}

    id: str = Field(..., description="Unique flight identifier")
    flight_number: str = Field(..., description="Flight code, e.g. IB3402")
    airline: str = Field(..., description="Airline name")
    origin: str = Field(..., description="Origin city")
    origin_code: str = Field(..., description="IATA origin airport code, e.g. MAD")
    destination: str = Field(..., description="Destination city")
    destination_code: str = Field(..., description="IATA destination airport code")
    flight_type: FlightType = Field(default=FlightType.DIRECT)
    stops: list[str] = Field(default_factory=list, description="Intermediate stopover cities")
    duration_minutes: int = Field(..., gt=0, description="Total flight duration in minutes")


class FlightAvailability(BaseModel):
    """Availability and fare for a flight on a specific date."""

    model_config = {"frozen": True}

    flight: Flight
    departure_datetime: datetime = Field(..., description="Departure date and time")
    arrival_datetime: datetime = Field(..., description="Estimated arrival date and time")
    flight_class: FlightClass = Field(..., description="Service class")
    available_seats: int = Field(..., ge=0, description="Available seats in this class")
    price_per_person: float = Field(..., gt=0, description="Price per passenger")
    currency: str = Field(default="USD", description="ISO 4217 currency code")
    baggage_included: bool = Field(default=False, description="Checked baggage included in price")
    free_cancellation: bool = Field(default=False, description="Free cancellation allowed")
