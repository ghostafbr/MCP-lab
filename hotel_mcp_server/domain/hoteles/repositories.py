"""
Domain Layer – Interfaces de repositorio (Ports) del dominio Hoteles.

Define los contratos que la capa de infraestructura debe implementar.
Garantiza la Inversión de Dependencias (DIP): el caso de uso depende
de la abstracción, NUNCA de la implementación concreta.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from hotel_mcp_server.domain.hoteles.entities import Amenity, Disponibilidad


class HotelRepository(ABC):
    """
    Puerto de salida: contrato para consultar disponibilidad hotelera.

    Cualquier adaptador (API externa, base de datos, mock) debe
    implementar este contrato.
    """

    @abstractmethod
    async def buscar_disponibilidad(
        self,
        destino: str,
        fecha_entrada: date,
        fecha_salida: date,
        estrellas: Optional[int] = None,
        amenities: Optional[list[Amenity]] = None,
    ) -> list[Disponibilidad]:
        """
        Busca hoteles disponibles según los criterios proporcionados.

        Args:
            destino: Ciudad o región de búsqueda.
            fecha_entrada: Fecha de check-in.
            fecha_salida: Fecha de check-out.
            estrellas: Filtro opcional de categoría (1-5).
            amenities: Filtro opcional de amenidades requeridas.

        Returns:
            Lista de objetos Disponibilidad con los resultados.

        Raises:
            HotelRepositoryError: si ocurre un error al consultar la fuente.
        """
        ...


class HotelRepositoryError(Exception):
    """Excepción base para errores del repositorio de hoteles."""

    def __init__(self, message: str, cause: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.cause = cause
