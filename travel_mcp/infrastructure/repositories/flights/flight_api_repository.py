"""
Infrastructure Layer – Mock flight repository implementation.

In-memory adapter implementing the FlightRepository port.
Includes 10 demo flights between Latin American and Spanish cities.
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import date, datetime, timedelta
from typing import Optional

from travel_mcp.domain.flights.entities import (
    Flight,
    FlightAvailability,
    FlightClass,
    FlightType,
)
from travel_mcp.domain.flights.repositories import FlightRepository, FlightRepositoryError

logger = logging.getLogger(__name__)


def _normalize(text: str) -> str:
    """Normalize text for search: lowercase and strip accents."""
    import unicodedata
    return unicodedata.normalize("NFD", text.lower()).encode("ascii", "ignore").decode("ascii")


# ─── Demo data ───────────────────────────────────────────────────────────────

_MOCK_FLIGHTS: list[dict] = [
    {
        "flight_number": "IB3402", "airline": "Iberia",
        "origin": "Madrid", "origin_code": "MAD",
        "destination": "Buenos Aires", "destination_code": "EZE",
        "flight_type": FlightType.DIRECT, "stops": [],
        "duration_minutes": 750,
        "departure_time": "23:00",
    },
    {
        "flight_number": "AV204", "airline": "Avianca",
        "origin": "Bogotá", "origin_code": "BOG",
        "destination": "Cancún", "destination_code": "CUN",
        "flight_type": FlightType.DIRECT, "stops": [],
        "duration_minutes": 195,
        "departure_time": "06:30",
    },
    {
        "flight_number": "LA800", "airline": "LATAM Airlines",
        "origin": "Lima", "origin_code": "LIM",
        "destination": "Madrid", "destination_code": "MAD",
        "flight_type": FlightType.DIRECT, "stops": [],
        "duration_minutes": 720,
        "departure_time": "21:15",
    },
    {
        "flight_number": "AM490", "airline": "Aeroméxico",
        "origin": "Cancún", "origin_code": "CUN",
        "destination": "Madrid", "destination_code": "MAD",
        "flight_type": FlightType.DIRECT, "stops": [],
        "duration_minutes": 600,
        "departure_time": "22:45",
    },
    {
        "flight_number": "IB6841", "airline": "Iberia",
        "origin": "Madrid", "origin_code": "MAD",
        "destination": "Bogotá", "destination_code": "BOG",
        "flight_type": FlightType.DIRECT, "stops": [],
        "duration_minutes": 570,
        "departure_time": "11:00",
    },
    {
        "flight_number": "AV965", "airline": "Avianca",
        "origin": "Buenos Aires", "origin_code": "EZE",
        "destination": "Bogotá", "destination_code": "BOG",
        "flight_type": FlightType.DIRECT, "stops": [],
        "duration_minutes": 330,
        "departure_time": "08:20",
    },
    {
        "flight_number": "LA504", "airline": "LATAM Airlines",
        "origin": "Lima", "origin_code": "LIM",
        "destination": "Cuenca", "destination_code": "CUE",
        "flight_type": FlightType.CONNECTING, "stops": ["Guayaquil"],
        "duration_minutes": 145,
        "departure_time": "07:00",
    },
    {
        "flight_number": "G3100", "airline": "Gol Linhas Aéreas",
        "origin": "Buenos Aires", "origin_code": "EZE",
        "destination": "Lima", "destination_code": "LIM",
        "flight_type": FlightType.CONNECTING, "stops": ["São Paulo"],
        "duration_minutes": 420,
        "departure_time": "14:30",
    },
    {
        "flight_number": "UX050", "airline": "Air Europa",
        "origin": "Madrid", "origin_code": "MAD",
        "destination": "Cancún", "destination_code": "CUN",
        "flight_type": FlightType.DIRECT, "stops": [],
        "duration_minutes": 660,
        "departure_time": "09:30",
    },
    {
        "flight_number": "CM212", "airline": "Copa Airlines",
        "origin": "Bogotá", "origin_code": "BOG",
        "destination": "Lima", "destination_code": "LIM",
        "flight_type": FlightType.DIRECT, "stops": [],
        "duration_minutes": 210,
        "departure_time": "10:45",
    },
]

_BASE_PRICES: dict[FlightClass, tuple[float, float]] = {
    FlightClass.ECONOMY:  (150.0, 800.0),
    FlightClass.BUSINESS: (800.0, 3000.0),
    FlightClass.FIRST:    (3000.0, 8000.0),
}


# ─── Mock repository ─────────────────────────────────────────────────────────


class MockFlightRepository(FlightRepository):
    """
    In-memory flight repository implementation.

    Filters mock flights by origin, destination and class.
    Generates random prices and availability for each query.
    """

    async def search_flights(
        self,
        origin: str,
        destination: str,
        departure_date: date,
        return_date: Optional[date] = None,
        passengers: int = 1,
        flight_class: Optional[FlightClass] = None,
    ) -> list[FlightAvailability]:
        logger.info(
            "MockFlightRepository: searching flights from '%s' to '%s'", origin, destination
        )

        results: list[FlightAvailability] = []
        classes_to_search = [flight_class] if flight_class else list(FlightClass)

        for data in _MOCK_FLIGHTS:
            # Filter by origin (city or IATA code, accent-insensitive, case-insensitive)
            origin_norm = _normalize(origin)
            if (
                origin_norm not in _normalize(data["origin"])
                and origin_norm not in data["origin_code"].lower()
            ):
                continue

            # Filter by destination (city or IATA code, accent-insensitive, case-insensitive)
            dest_norm = _normalize(destination)
            if (
                dest_norm not in _normalize(data["destination"])
                and dest_norm not in data["destination_code"].lower()
            ):
                continue

            flight = Flight(
                id=str(uuid.uuid4()),
                flight_number=data["flight_number"],
                airline=data["airline"],
                origin=data["origin"],
                origin_code=data["origin_code"],
                destination=data["destination"],
                destination_code=data["destination_code"],
                flight_type=data["flight_type"],
                stops=data["stops"],
                duration_minutes=data["duration_minutes"],
            )

            # Build departure and arrival datetimes
            hour, minute = map(int, data["departure_time"].split(":"))
            dt_departure = datetime(
                departure_date.year, departure_date.month, departure_date.day, hour, minute
            )
            dt_arrival = dt_departure + timedelta(minutes=data["duration_minutes"])

            # Generate one availability per requested class
            for cls in classes_to_search:
                price_min, price_max = _BASE_PRICES[cls]
                # Connecting flights are slightly cheaper in economy
                if data["flight_type"] == FlightType.CONNECTING and cls == FlightClass.ECONOMY:
                    price_max *= 0.85

                price = round(random.uniform(price_min, price_max), 2)
                seats = random.randint(0, 30)

                # Only include if enough seats are available
                if seats < passengers:
                    continue

                results.append(
                    FlightAvailability(
                        flight=flight,
                        departure_datetime=dt_departure,
                        arrival_datetime=dt_arrival,
                        flight_class=cls,
                        available_seats=seats,
                        price_per_person=price,
                        currency="USD",
                        baggage_included=(cls != FlightClass.ECONOMY),
                        free_cancellation=(cls == FlightClass.FIRST),
                    )
                )

        return results
