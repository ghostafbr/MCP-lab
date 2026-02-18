"""
Infrastructure Layer – Hotel repository implementations.

Adapters implementing the HotelRepository port defined in the domain.

Includes:
  - MockHotelRepository: in-memory demo data (8 hotels).
  - HttpHotelRepository: queries an external REST API using httpx.
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import date
from typing import Optional

import httpx

from travel_mcp.domain.hotels.entities import Amenity, Hotel, HotelAvailability
from travel_mcp.domain.hotels.repositories import HotelRepository, HotelRepositoryError

logger = logging.getLogger(__name__)


def _normalize(text: str) -> str:
    """Normalize text for search: lowercase and strip accents."""
    import unicodedata
    return unicodedata.normalize("NFD", text.lower()).encode("ascii", "ignore").decode("ascii")


# ─── Demo data ───────────────────────────────────────────────────────────────

_MOCK_HOTELS: list[dict] = [
    {
        "name": "Hotel Sol Caribe",
        "address": "Blvd. Kukulcán Km 12.5",
        "city": "Cancún",
        "country": "México",
        "stars": 5,
        "amenities": [Amenity.WIFI, Amenity.POOL, Amenity.SPA, Amenity.RESTAURANT, Amenity.BAR],
    },
    {
        "name": "Posada del Lago",
        "address": "Av. Rivadavia 1234",
        "city": "Buenos Aires",
        "country": "Argentina",
        "stars": 3,
        "amenities": [Amenity.WIFI, Amenity.BREAKFAST_INCLUDED, Amenity.AIR_CONDITIONING],
    },
    {
        "name": "Gran Hotel Meliá",
        "address": "Gran Vía 45",
        "city": "Madrid",
        "country": "España",
        "stars": 4,
        "amenities": [Amenity.WIFI, Amenity.GYM, Amenity.RESTAURANT, Amenity.SPA],
    },
    {
        "name": "Resort Playa Dorada",
        "address": "Km 8 Carretera Costera",
        "city": "Cancún",
        "country": "México",
        "stars": 4,
        "amenities": [Amenity.WIFI, Amenity.POOL, Amenity.RESTAURANT, Amenity.PET_FRIENDLY],
    },
    {
        "name": "Hotel Boutique La Rosa",
        "address": "Calle Serrano 22",
        "city": "Madrid",
        "country": "España",
        "stars": 3,
        "amenities": [Amenity.WIFI, Amenity.BREAKFAST_INCLUDED, Amenity.BAR],
    },
    {
        "name": "NH Collection Bogotá",
        "address": "Carrera 7 # 72-41",
        "city": "Bogotá",
        "country": "Colombia",
        "stars": 5,
        "amenities": [Amenity.WIFI, Amenity.GYM, Amenity.SPA, Amenity.RESTAURANT, Amenity.PARKING],
    },
    {
        "name": "Hilton Lima Miraflores",
        "address": "Av. La Paz 1099",
        "city": "Lima",
        "country": "Perú",
        "stars": 5,
        "amenities": [Amenity.WIFI, Amenity.POOL, Amenity.GYM, Amenity.RESTAURANT, Amenity.BAR],
    },
    {
        "name": "Hostal El Viajero",
        "address": "Calle Larga 5-67",
        "city": "Cuenca",
        "country": "Ecuador",
        "stars": 2,
        "amenities": [Amenity.WIFI, Amenity.BREAKFAST_INCLUDED],
    },
]


# ─── Mock repository (for PoC) ───────────────────────────────────────────────


class MockHotelRepository(HotelRepository):
    """
    In-memory hotel repository implementation.

    Generates random availability data from a static catalog.
    Useful for development and testing without external service dependencies.
    """

    async def search_availability(
        self,
        destination: str,
        check_in: date,
        check_out: date,
        stars: Optional[int] = None,
        amenities: Optional[list[Amenity]] = None,
    ) -> list[HotelAvailability]:
        logger.info("MockHotelRepository: searching hotels in '%s'", destination)

        results: list[HotelAvailability] = []

        for data in _MOCK_HOTELS:
            # Filter by destination (partial match, accent-insensitive, case-insensitive)
            dest_norm = _normalize(destination)
            if dest_norm not in _normalize(data["city"]) and \
               dest_norm not in _normalize(data["country"]):
                continue

            # Filter by star rating
            if stars is not None and data["stars"] != stars:
                continue

            # Filter by amenities
            if amenities:
                hotel_amenities = set(data["amenities"])
                if not set(amenities).issubset(hotel_amenities):
                    continue

            hotel = Hotel(
                id=str(uuid.uuid4()),
                name=data["name"],
                address=data["address"],
                city=data["city"],
                country=data["country"],
                stars=data["stars"],
                amenities=data["amenities"],
            )

            availability = HotelAvailability(
                hotel=hotel,
                check_in=check_in,
                check_out=check_out,
                available_rooms=random.randint(1, 15),
                price_per_night=round(random.uniform(50.0, 500.0), 2),
                currency="USD",
            )

            results.append(availability)

        return results


# ─── HTTP repository (production) ────────────────────────────────────────────


class HttpHotelRepository(HotelRepository):
    """
    Hotel repository implementation querying an external REST API using httpx.

    Expects the API to return JSON with the expected structure.
    Configured via `base_url` and optionally an `api_key`.
    """

    def __init__(self, base_url: str, api_key: Optional[str] = None, timeout: float = 30.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = timeout

    async def search_availability(
        self,
        destination: str,
        check_in: date,
        check_out: date,
        stars: Optional[int] = None,
        amenities: Optional[list[Amenity]] = None,
    ) -> list[HotelAvailability]:
        headers: dict[str, str] = {"Accept": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        params: dict[str, str] = {
            "destination": destination,
            "check_in": check_in.isoformat(),
            "check_out": check_out.isoformat(),
        }
        if stars is not None:
            params["stars"] = str(stars)
        if amenities:
            params["amenities"] = ",".join(a.value for a in amenities)

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(
                    f"{self._base_url}/api/v1/hotels/availability",
                    headers=headers,
                    params=params,
                )
                response.raise_for_status()
                data = response.json()

        except httpx.HTTPStatusError as exc:
            raise HotelRepositoryError(
                f"API responded with status {exc.response.status_code}",
                cause=exc,
            ) from exc
        except httpx.RequestError as exc:
            raise HotelRepositoryError(
                f"Connection error with hotel API: {exc}",
                cause=exc,
            ) from exc

        results: list[HotelAvailability] = []
        for item in data.get("results", []):
            hotel = Hotel(
                id=item["id"],
                name=item["name"],
                address=item.get("address", ""),
                city=item.get("city", destination),
                country=item.get("country", ""),
                stars=item.get("stars", 3),
                amenities=[
                    Amenity(a)
                    for a in item.get("amenities", [])
                    if a in Amenity._value2member_map_
                ],
            )
            results.append(
                HotelAvailability(
                    hotel=hotel,
                    check_in=check_in,
                    check_out=check_out,
                    available_rooms=item.get("available_rooms", 0),
                    price_per_night=float(item.get("price_per_night", 0)),
                    currency=item.get("currency", "USD"),
                )
            )

        return results
