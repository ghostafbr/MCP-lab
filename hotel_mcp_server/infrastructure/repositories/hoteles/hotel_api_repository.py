"""
Infrastructure Layer – Implementaciones del repositorio de hoteles.

Adaptadores que implementan el puerto HotelRepository definido en el dominio.

Incluye:
  - MockHotelRepository: datos de demostración en memoria (8 hoteles).
  - HttpHotelRepository: consulta una API REST externa con httpx.
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import date
from typing import Optional

import httpx

from hotel_mcp_server.domain.hoteles.entities import Amenity, Disponibilidad, Hotel
from hotel_mcp_server.domain.hoteles.repositories import HotelRepository, HotelRepositoryError

logger = logging.getLogger(__name__)


def _normalizar(texto: str) -> str:
    """Normaliza texto para búsqueda: minúsculas y sin tildes."""
    import unicodedata
    return unicodedata.normalize("NFD", texto.lower()).encode("ascii", "ignore").decode("ascii")


# ─── Datos de demostración ───────────────────────────────────────────────────

_MOCK_HOTELS: list[dict] = [
    {
        "nombre": "Hotel Sol Caribe",
        "direccion": "Blvd. Kukulcán Km 12.5",
        "ciudad": "Cancún",
        "pais": "México",
        "estrellas": 5,
        "amenities": [Amenity.WIFI, Amenity.PISCINA, Amenity.SPA, Amenity.RESTAURANTE, Amenity.BAR],
    },
    {
        "nombre": "Posada del Lago",
        "direccion": "Av. Rivadavia 1234",
        "ciudad": "Buenos Aires",
        "pais": "Argentina",
        "estrellas": 3,
        "amenities": [Amenity.WIFI, Amenity.DESAYUNO_INCLUIDO, Amenity.AIRE_ACONDICIONADO],
    },
    {
        "nombre": "Gran Hotel Meliá",
        "direccion": "Gran Vía 45",
        "ciudad": "Madrid",
        "pais": "España",
        "estrellas": 4,
        "amenities": [Amenity.WIFI, Amenity.GIMNASIO, Amenity.RESTAURANTE, Amenity.SPA],
    },
    {
        "nombre": "Resort Playa Dorada",
        "direccion": "Km 8 Carretera Costera",
        "ciudad": "Cancún",
        "pais": "México",
        "estrellas": 4,
        "amenities": [Amenity.WIFI, Amenity.PISCINA, Amenity.RESTAURANTE, Amenity.PET_FRIENDLY],
    },
    {
        "nombre": "Hotel Boutique La Rosa",
        "direccion": "Calle Serrano 22",
        "ciudad": "Madrid",
        "pais": "España",
        "estrellas": 3,
        "amenities": [Amenity.WIFI, Amenity.DESAYUNO_INCLUIDO, Amenity.BAR],
    },
    {
        "nombre": "NH Collection Bogotá",
        "direccion": "Carrera 7 # 72-41",
        "ciudad": "Bogotá",
        "pais": "Colombia",
        "estrellas": 5,
        "amenities": [Amenity.WIFI, Amenity.GIMNASIO, Amenity.SPA, Amenity.RESTAURANTE, Amenity.ESTACIONAMIENTO],
    },
    {
        "nombre": "Hilton Lima Miraflores",
        "direccion": "Av. La Paz 1099",
        "ciudad": "Lima",
        "pais": "Perú",
        "estrellas": 5,
        "amenities": [Amenity.WIFI, Amenity.PISCINA, Amenity.GIMNASIO, Amenity.RESTAURANTE, Amenity.BAR],
    },
    {
        "nombre": "Hostal El Viajero",
        "direccion": "Calle Larga 5-67",
        "ciudad": "Cuenca",
        "pais": "Ecuador",
        "estrellas": 2,
        "amenities": [Amenity.WIFI, Amenity.DESAYUNO_INCLUIDO],
    },
]


# ─── Repositorio Mock (para PoC) ─────────────────────────────────────────────


class MockHotelRepository(HotelRepository):
    """
    Implementación in-memory del repositorio de hoteles.

    Genera datos aleatorios de disponibilidad a partir de un catálogo
    estático. Útil para desarrollo y pruebas sin depender de servicios externos.
    """

    async def buscar_disponibilidad(
        self,
        destino: str,
        fecha_entrada: date,
        fecha_salida: date,
        estrellas: Optional[int] = None,
        amenities: Optional[list[Amenity]] = None,
    ) -> list[Disponibilidad]:
        logger.info("MockHotelRepository: buscando hoteles en '%s'", destino)

        resultados: list[Disponibilidad] = []

        for data in _MOCK_HOTELS:
            # Filtrar por destino (búsqueda parcial, sin tildes, case-insensitive)
            destino_norm = _normalizar(destino)
            if destino_norm not in _normalizar(data["ciudad"]) and \
               destino_norm not in _normalizar(data["pais"]):
                continue

            # Filtrar por estrellas
            if estrellas is not None and data["estrellas"] != estrellas:
                continue

            # Filtrar por amenities
            if amenities:
                hotel_amenities = set(data["amenities"])
                if not set(amenities).issubset(hotel_amenities):
                    continue

            hotel = Hotel(
                id=str(uuid.uuid4()),
                nombre=data["nombre"],
                direccion=data["direccion"],
                ciudad=data["ciudad"],
                pais=data["pais"],
                estrellas=data["estrellas"],
                amenities=data["amenities"],
            )

            disponibilidad = Disponibilidad(
                hotel=hotel,
                fecha_entrada=fecha_entrada,
                fecha_salida=fecha_salida,
                habitaciones_disponibles=random.randint(1, 15),
                precio_por_noche=round(random.uniform(50.0, 500.0), 2),
                moneda="USD",
            )

            resultados.append(disponibilidad)

        return resultados


# ─── Repositorio con API externa (producción) ─────────────────────────────────


class HttpHotelRepository(HotelRepository):
    """
    Implementación que consulta una API REST externa usando httpx.

    Espera que la API devuelva JSON con la estructura esperada.
    Se configura a través de `base_url` y opcionalmente un `api_key`.
    """

    def __init__(self, base_url: str, api_key: Optional[str] = None, timeout: float = 30.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = timeout

    async def buscar_disponibilidad(
        self,
        destino: str,
        fecha_entrada: date,
        fecha_salida: date,
        estrellas: Optional[int] = None,
        amenities: Optional[list[Amenity]] = None,
    ) -> list[Disponibilidad]:
        headers: dict[str, str] = {"Accept": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        params: dict[str, str] = {
            "destino": destino,
            "fecha_entrada": fecha_entrada.isoformat(),
            "fecha_salida": fecha_salida.isoformat(),
        }
        if estrellas is not None:
            params["estrellas"] = str(estrellas)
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
                f"API respondió con status {exc.response.status_code}",
                cause=exc,
            ) from exc
        except httpx.RequestError as exc:
            raise HotelRepositoryError(
                f"Error de conexión con la API de hoteles: {exc}",
                cause=exc,
            ) from exc

        resultados: list[Disponibilidad] = []
        for item in data.get("results", []):
            hotel = Hotel(
                id=item["id"],
                nombre=item["name"],
                direccion=item.get("address", ""),
                ciudad=item.get("city", destino),
                pais=item.get("country", ""),
                estrellas=item.get("stars", 3),
                amenities=[
                    Amenity(a)
                    for a in item.get("amenities", [])
                    if a in Amenity._value2member_map_
                ],
            )
            resultados.append(
                Disponibilidad(
                    hotel=hotel,
                    fecha_entrada=fecha_entrada,
                    fecha_salida=fecha_salida,
                    habitaciones_disponibles=item.get("available_rooms", 0),
                    precio_por_noche=float(item.get("price_per_night", 0)),
                    moneda=item.get("currency", "USD"),
                )
            )

        return resultados
