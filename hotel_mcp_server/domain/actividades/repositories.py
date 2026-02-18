"""
Domain Layer – Interfaces de repositorio (Ports) del dominio Actividades.

Define el contrato que la capa de infraestructura debe implementar.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from hotel_mcp_server.domain.actividades.entities import (
    CategoriaActividad,
    DisponibilidadActividad,
)


class ActividadRepository(ABC):
    """
    Puerto de salida: contrato para consultar disponibilidad de actividades turísticas.

    Cualquier adaptador (API externa, base de datos, mock) debe implementar este contrato.
    """

    @abstractmethod
    async def buscar_actividades(
        self,
        destino: str,
        fecha: date,
        categoria: Optional[CategoriaActividad] = None,
        max_precio_por_persona: Optional[float] = None,
    ) -> list[DisponibilidadActividad]:
        """
        Busca actividades disponibles en un destino para una fecha.

        Args:
            destino: Ciudad o región de búsqueda.
            fecha: Fecha de realización.
            categoria: Filtro opcional de categoría.
            max_precio_por_persona: Precio máximo por persona. Opcional.

        Returns:
            Lista de DisponibilidadActividad con los resultados.

        Raises:
            ActividadRepositoryError: si ocurre un error al consultar la fuente.
        """
        ...


class ActividadRepositoryError(Exception):
    """Excepción base para errores del repositorio de actividades."""

    def __init__(self, message: str, cause: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.cause = cause
