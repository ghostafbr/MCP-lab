"""
Application Layer – Use case: Hotel search.

Orchestrates hotel availability search by delegating to the injected
repository and transforming domain entities into response DTOs.

Principles applied:
  - SRP: single responsibility: orchestrate hotel search.
  - DIP: depends on HotelRepository (abstraction), not on implementations.
  - OCP: extensible by injecting different repositories without modifying this module.
"""

from __future__ import annotations

import logging

from travel_mcp.application.hotels.dtos import (
    HotelAvailabilityResponse,
    SearchHotelsRequest,
    SearchHotelsResponse,
)
from travel_mcp.domain.hotels.repositories import HotelRepository, HotelRepositoryError

logger = logging.getLogger(__name__)


class SearchHotelsUseCase:
    """
    Use case: Search hotel availability.

    Receives a request DTO, delegates the query to the injected repository,
    and returns a response DTO.
    """

    def __init__(self, repository: HotelRepository) -> None:
        """
        Args:
            repository: Concrete implementation of the HotelRepository port,
                        injected at composition time.
        """
        self._repository = repository

    async def execute(self, request: SearchHotelsRequest) -> SearchHotelsResponse:
        """
        Execute the hotel availability search.

        Args:
            request: Validated request data.

        Returns:
            SearchHotelsResponse with the hotels found.

        Raises:
            HotelRepositoryError: if the repository fails.
        """
        logger.info(
            "Searching hotels in '%s' from %s to %s (stars=%s, amenities=%s)",
            request.destination,
            request.check_in,
            request.check_out,
            request.stars,
            request.amenities,
        )

        availabilities = await self._repository.search_availability(
            destination=request.destination,
            check_in=request.check_in,
            check_out=request.check_out,
            stars=request.stars,
            amenities=request.amenities,
        )

        nights = (request.check_out - request.check_in).days

        hotels: list[HotelAvailabilityResponse] = []
        for avail in availabilities:
            hotels.append(
                HotelAvailabilityResponse(
                    hotel_id=avail.hotel.id,
                    name=avail.hotel.name,
                    city=avail.hotel.city,
                    country=avail.hotel.country,
                    stars=avail.hotel.stars,
                    amenities=[a.value for a in avail.hotel.amenities],
                    check_in=avail.check_in,
                    check_out=avail.check_out,
                    available_rooms=avail.available_rooms,
                    price_per_night=avail.price_per_night,
                    currency=avail.currency,
                    total_price=round(avail.price_per_night * nights, 2),
                )
            )

        logger.info("Found %d available hotels", len(hotels))

        return SearchHotelsResponse(
            destination=request.destination,
            total_results=len(hotels),
            hotels=hotels,
        )
