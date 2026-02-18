"""
Domain Layer – Activity repository interfaces (Ports).

Defines the contract that the infrastructure layer must implement.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from travel_mcp.domain.activities.entities import (
    ActivityAvailability,
    ActivityCategory,
)


class ActivityRepository(ABC):
    """
    Output port: contract for querying tourist activity availability.

    Any adapter (external API, database, mock) must implement this contract.
    """

    @abstractmethod
    async def search_activities(
        self,
        destination: str,
        date: date,
        category: Optional[ActivityCategory] = None,
        max_price_per_person: Optional[float] = None,
    ) -> list[ActivityAvailability]:
        """
        Search for available activities in a destination on a given date.

        Args:
            destination: City or region to search.
            date: Activity date.
            category: Optional category filter.
            max_price_per_person: Maximum price per person. Optional.

        Returns:
            List of ActivityAvailability with the results.

        Raises:
            ActivityRepositoryError: if an error occurs while querying the source.
        """
        ...


class ActivityRepositoryError(Exception):
    """Base exception for activity repository errors."""

    def __init__(self, message: str, cause: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.cause = cause
