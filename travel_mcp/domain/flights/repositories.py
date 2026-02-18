"""
Domain Layer – Flight repository interfaces (Ports).

Defines the contract that the infrastructure layer must implement.
Ensures Dependency Inversion (DIP).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from travel_mcp.domain.flights.entities import FlightAvailability, FlightClass


class FlightRepository(ABC):
    """
    Output port: contract for querying flight availability.

    Any adapter (external API, database, mock) must implement this contract.
    """

    @abstractmethod
    async def search_flights(
        self,
        origin: str,
        destination: str,
        departure_date: date,
        return_date: Optional[date] = None,
        passengers: int = 1,
        flight_class: Optional[FlightClass] = None,
    ) -> list[FlightAvailability]:
        """
        Search for available flights between origin and destination.

        Args:
            origin: Origin city or IATA code.
            destination: Destination city or IATA code.
            departure_date: Departure date.
            return_date: Return date for round-trip. Returns outbound flights only.
            passengers: Number of passengers (to verify seat availability).
            flight_class: Desired service class.

        Returns:
            List of FlightAvailability with the results.

        Raises:
            FlightRepositoryError: if an error occurs while querying the source.
        """
        ...


class FlightRepositoryError(Exception):
    """Base exception for flight repository errors."""

    def __init__(self, message: str, cause: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.cause = cause
