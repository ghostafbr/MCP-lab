"""
Application Layer – Use case: Flight search.

Orchestrates flight availability search by delegating to the injected
repository and transforming domain entities into response DTOs.

Principles applied:
  - SRP: single responsibility: orchestrate flight search.
  - DIP: depends on FlightRepository (abstraction), not on implementations.
"""

from __future__ import annotations

import logging

from travel_mcp.application.flights.dtos import (
    FlightAvailabilityResponse,
    SearchFlightsRequest,
    SearchFlightsResponse,
)
from travel_mcp.domain.flights.repositories import FlightRepository, FlightRepositoryError

logger = logging.getLogger(__name__)


class SearchFlightsUseCase:
    """
    Use case: Search flight availability.

    Receives a request DTO, delegates the query to the injected repository,
    and returns a response DTO.
    """

    def __init__(self, repository: FlightRepository) -> None:
        """
        Args:
            repository: Concrete implementation of the FlightRepository port,
                        injected at composition time.
        """
        self._repository = repository

    async def execute(self, request: SearchFlightsRequest) -> SearchFlightsResponse:
        """
        Execute the flight availability search.

        Args:
            request: Validated request data.

        Returns:
            SearchFlightsResponse with the flights found.

        Raises:
            FlightRepositoryError: if the repository fails.
        """
        logger.info(
            "Searching flights from '%s' to '%s' on %s (passengers=%d, class=%s)",
            request.origin,
            request.destination,
            request.departure_date,
            request.passengers,
            request.flight_class,
        )

        availabilities = await self._repository.search_flights(
            origin=request.origin,
            destination=request.destination,
            departure_date=request.departure_date,
            return_date=request.return_date,
            passengers=request.passengers,
            flight_class=request.flight_class,
        )

        flights: list[FlightAvailabilityResponse] = []
        for avail in availabilities:
            flights.append(
                FlightAvailabilityResponse(
                    flight_id=avail.flight.id,
                    flight_number=avail.flight.flight_number,
                    airline=avail.flight.airline,
                    origin=avail.flight.origin,
                    origin_code=avail.flight.origin_code,
                    destination=avail.flight.destination,
                    destination_code=avail.flight.destination_code,
                    departure_datetime=avail.departure_datetime,
                    arrival_datetime=avail.arrival_datetime,
                    duration_minutes=avail.flight.duration_minutes,
                    flight_type=avail.flight.flight_type.value,
                    stops=avail.flight.stops,
                    flight_class=avail.flight_class.value,
                    available_seats=avail.available_seats,
                    price_per_person=avail.price_per_person,
                    total_price=round(avail.price_per_person * request.passengers, 2),
                    currency=avail.currency,
                    baggage_included=avail.baggage_included,
                    free_cancellation=avail.free_cancellation,
                )
            )

        logger.info("Found %d available flights", len(flights))

        return SearchFlightsResponse(
            origin=request.origin,
            destination=request.destination,
            departure_date=request.departure_date,
            return_date=request.return_date,
            passengers=request.passengers,
            total_results=len(flights),
            flights=flights,
        )
