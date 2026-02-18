"""
Domain Layer – Hotel repository interfaces (Ports).

Defines the contracts that the infrastructure layer must implement.
Ensures Dependency Inversion (DIP): use cases depend on abstractions, never on concretions.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from travel_mcp.domain.hotels.entities import Amenity, HotelAvailability


class HotelRepository(ABC):
    """
    Output port: contract for querying hotel availability.

    Any adapter (external API, database, mock) must implement this contract.
    """

    @abstractmethod
    async def search_availability(
        self,
        destination: str,
        check_in: date,
        check_out: date,
        stars: Optional[int] = None,
        amenities: Optional[list[Amenity]] = None,
    ) -> list[HotelAvailability]:
        """
        Search for available hotels matching the given criteria.

        Args:
            destination: City or region to search.
            check_in: Check-in date.
            check_out: Check-out date.
            stars: Optional star rating filter (1-5).
            amenities: Optional list of required amenities.

        Returns:
            List of HotelAvailability objects with the results.

        Raises:
            HotelRepositoryError: if an error occurs while querying the source.
        """
        ...


class HotelRepositoryError(Exception):
    """Base exception for hotel repository errors."""

    def __init__(self, message: str, cause: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.cause = cause
