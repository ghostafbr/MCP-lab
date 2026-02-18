"""
Application Layer – Use case: Tourist activity search.

Orchestrates activity search by delegating to the injected repository
and transforming domain entities into response DTOs.

Principles applied:
  - SRP: single responsibility: orchestrate activity search.
  - DIP: depends on ActivityRepository (abstraction), not on implementations.
"""

from __future__ import annotations

import logging

from travel_mcp.application.activities.dtos import (
    ActivityAvailabilityResponse,
    SearchActivitiesRequest,
    SearchActivitiesResponse,
)
from travel_mcp.domain.activities.repositories import (
    ActivityRepository,
    ActivityRepositoryError,
)

logger = logging.getLogger(__name__)


class SearchActivitiesUseCase:
    """
    Use case: Search tourist activity availability.

    Receives a request DTO, delegates the query to the injected repository,
    and returns a response DTO.
    """

    def __init__(self, repository: ActivityRepository) -> None:
        """
        Args:
            repository: Concrete implementation of the ActivityRepository port,
                        injected at composition time.
        """
        self._repository = repository

    async def execute(self, request: SearchActivitiesRequest) -> SearchActivitiesResponse:
        """
        Execute the activity availability search.

        Args:
            request: Validated request data.

        Returns:
            SearchActivitiesResponse with the activities found.

        Raises:
            ActivityRepositoryError: if the repository fails.
        """
        logger.info(
            "Searching activities in '%s' on %s (category=%s, max_price=%s)",
            request.destination,
            request.activity_date,
            request.category,
            request.max_price_per_person,
        )

        availabilities = await self._repository.search_activities(
            destination=request.destination,
            date=request.activity_date,
            category=request.category,
            max_price_per_person=request.max_price_per_person,
        )

        activities: list[ActivityAvailabilityResponse] = []
        for avail in availabilities:
            activities.append(
                ActivityAvailabilityResponse(
                    activity_id=avail.activity.id,
                    name=avail.activity.name,
                    description=avail.activity.description,
                    city=avail.activity.city,
                    country=avail.activity.country,
                    category=avail.activity.category.value,
                    duration_hours=avail.activity.duration_hours,
                    difficulty=avail.activity.difficulty.value,
                    languages=avail.activity.languages,
                    max_participants=avail.activity.max_participants,
                    activity_date=avail.activity_date,
                    available_spots=avail.available_spots,
                    price_per_person=avail.price_per_person,
                    currency=avail.currency,
                    includes=avail.includes,
                    meeting_point=avail.meeting_point,
                )
            )

        logger.info("Found %d available activities", len(activities))

        return SearchActivitiesResponse(
            destination=request.destination,
            activity_date=request.activity_date,
            total_results=len(activities),
            activities=activities,
        )
