"""
Application Layer – Use case: Complete travel package search.

Orchestrates a coordinated search of flights + hotels + activities for a
destination and date range. Returns all available options along with the
minimum estimated package price.

This is the only use case that combines multiple repositories. It is appropriate
in the application layer because it implements business orchestration logic
(not simple repository delegation).

Principles applied:
  - SRP: single responsibility: orchestrate a complete package search.
  - DIP: depends on abstractions (use cases), not on concrete repositories.
"""

from __future__ import annotations

import asyncio
import logging

from travel_mcp.application.activities.dtos import SearchActivitiesRequest
from travel_mcp.application.activities.use_cases import SearchActivitiesUseCase
from travel_mcp.application.hotels.dtos import SearchHotelsRequest
from travel_mcp.application.hotels.use_cases import SearchHotelsUseCase
from travel_mcp.application.packages.dtos import (
    MinimumPriceSummary,
    SearchPackageRequest,
    SearchPackageResponse,
)
from travel_mcp.application.flights.dtos import SearchFlightsRequest
from travel_mcp.application.flights.use_cases import SearchFlightsUseCase

logger = logging.getLogger(__name__)


class SearchPackageUseCase:
    """
    Use case: Search a complete travel package (flight + hotel + activities).

    Executes the three searches in parallel (asyncio.gather) to minimize latency,
    then combines results and calculates the minimum estimated package price.
    """

    def __init__(
        self,
        hotel_use_case: SearchHotelsUseCase,
        flight_use_case: SearchFlightsUseCase,
        activity_use_case: SearchActivitiesUseCase,
    ) -> None:
        """
        Args:
            hotel_use_case:    Hotel search use case.
            flight_use_case:   Flight search use case.
            activity_use_case: Activity search use case.
        """
        self._hotels = hotel_use_case
        self._flights = flight_use_case
        self._activities = activity_use_case

    async def execute(self, request: SearchPackageRequest) -> SearchPackageResponse:
        """
        Execute the parallel package search.

        Args:
            request: Validated package request data.

        Returns:
            SearchPackageResponse with all available options.
        """
        logger.info(
            "Searching travel package: %s → %s from %s to %s (%d passengers)",
            request.origin,
            request.destination,
            request.check_in,
            request.check_out,
            request.passengers,
        )

        nights = (request.check_out - request.check_in).days

        hotel_req = SearchHotelsRequest(
            destination=request.destination,
            check_in=request.check_in,
            check_out=request.check_out,
        )
        flight_req = SearchFlightsRequest(
            origin=request.origin,
            destination=request.destination,
            departure_date=request.check_in,
            return_date=request.check_out,
            passengers=request.passengers,
        )
        activity_req = SearchActivitiesRequest(
            destination=request.destination,
            activity_date=request.check_in,
        )

        # Run all three searches in parallel for minimum latency
        hotel_task = self._hotels.execute(hotel_req)
        flight_task = self._flights.execute(flight_req)

        if request.include_activities:
            hotel_resp, flight_resp, activity_resp = await asyncio.gather(
                hotel_task, flight_task, self._activities.execute(activity_req),
                return_exceptions=True,
            )
            # If any individual search fails, return an empty list rather than propagating
            activities_list = (
                activity_resp.activities
                if not isinstance(activity_resp, Exception)
                else []
            )
            if isinstance(activity_resp, Exception):
                logger.warning("Error searching activities for package: %s", activity_resp)
        else:
            hotel_resp, flight_resp = await asyncio.gather(
                hotel_task, flight_task, return_exceptions=True,
            )
            activities_list = []

        hotels_list = (
            hotel_resp.hotels if not isinstance(hotel_resp, Exception) else []
        )
        flights_list = (
            flight_resp.flights if not isinstance(flight_resp, Exception) else []
        )

        if isinstance(hotel_resp, Exception):
            logger.warning("Error searching hotels for package: %s", hotel_resp)
        if isinstance(flight_resp, Exception):
            logger.warning("Error searching flights for package: %s", flight_resp)

        # Calculate minimum estimated price
        min_flight = min((f.price_per_person for f in flights_list), default=None)
        min_hotel = min((h.price_per_night for h in hotels_list), default=None)

        min_package = 0.0
        if min_flight is not None:
            min_package += min_flight
        if min_hotel is not None:
            min_package += min_hotel * nights

        minimum_price = MinimumPriceSummary(
            min_flight_price_per_person=min_flight,
            min_hotel_price_per_night=min_hotel,
            nights=nights,
            min_estimated_package_price=round(min_package, 2),
            currency="USD",
        )

        logger.info(
            "Package found: %d flights, %d hotels, %d activities. Min price: $%.2f",
            len(flights_list), len(hotels_list), len(activities_list), min_package,
        )

        return SearchPackageResponse(
            origin=request.origin,
            destination=request.destination,
            check_in=request.check_in,
            check_out=request.check_out,
            nights=nights,
            passengers=request.passengers,
            available_flights=flights_list,
            available_hotels=hotels_list,
            available_activities=activities_list,
            minimum_price=minimum_price,
            total_options={
                "flights": len(flights_list),
                "hotels": len(hotels_list),
                "activities": len(activities_list),
            },
        )
