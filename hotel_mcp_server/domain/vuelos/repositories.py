"""
Domain Layer – Interfaces de repositorio (Ports) del dominio Vuelos.

Define el contrato que la capa de infraestructura debe implementar.
Garantiza la Inversión de Dependencias (DIP).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional

from hotel_mcp_server.domain.vuelos.entities import DisponibilidadVuelo, TipoClase


class VueloRepository(ABC):
    """
    Puerto de salida: contrato para consultar disponibilidad de vuelos.

    Cualquier adaptador (API externa, base de datos, mock) debe implementar este contrato.
    """

    @abstractmethod
    async def buscar_vuelos(
        self,
        origen: str,
        destino: str,
        fecha_salida: date,
        fecha_regreso: Optional[date] = None,
        pasajeros: int = 1,
        clase: Optional[TipoClase] = None,
    ) -> list[DisponibilidadVuelo]:
        """
        Busca vuelos disponibles entre origen y destino.

        Args:
            origen: Ciudad o código IATA de origen.
            destino: Ciudad o código IATA de destino.
            fecha_salida: Fecha de salida.
            fecha_regreso: Fecha de regreso (si es ida y vuelta). Solo devuelve vuelos de ida.
            pasajeros: Número de pasajeros (para verificar disponibilidad).
            clase: Clase de servicio deseada.

        Returns:
            Lista de DisponibilidadVuelo con los resultados.

        Raises:
            VueloRepositoryError: si ocurre un error al consultar la fuente.
        """
        ...


class VueloRepositoryError(Exception):
    """Excepción base para errores del repositorio de vuelos."""

    def __init__(self, message: str, cause: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.cause = cause
