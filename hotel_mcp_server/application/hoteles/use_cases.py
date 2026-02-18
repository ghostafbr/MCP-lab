"""
Application Layer – Caso de uso: Búsqueda de hoteles.

Orquesta la búsqueda de disponibilidad hotelera delegando en el repositorio
inyectado y transformando las entidades de dominio en DTOs de respuesta.

Principios aplicados:
  - SRP: única responsabilidad: orquestar la búsqueda de hoteles.
  - DIP: depende de HotelRepository (abstracción), no de implementaciones.
  - OCP: se puede extender inyectando distintos repositorios sin modificar este módulo.
"""

from __future__ import annotations

import logging

from hotel_mcp_server.application.hoteles.dtos import (
    BuscarHotelesRequest,
    BuscarHotelesResponse,
    HotelDisponibleResponse,
)
from hotel_mcp_server.domain.hoteles.repositories import HotelRepository, HotelRepositoryError

logger = logging.getLogger(__name__)


class SearchHotelsUseCase:
    """
    Caso de uso: Buscar disponibilidad de hoteles.

    Recibe un DTO de petición, delega la consulta al repositorio
    inyectado y devuelve un DTO de respuesta.
    """

    def __init__(self, repository: HotelRepository) -> None:
        """
        Args:
            repository: Implementación concreta del puerto HotelRepository,
                        inyectada en tiempo de composición.
        """
        self._repository = repository

    async def execute(self, request: BuscarHotelesRequest) -> BuscarHotelesResponse:
        """
        Ejecuta la búsqueda de hoteles disponibles.

        Args:
            request: Datos validados de la petición.

        Returns:
            BuscarHotelesResponse con los hoteles encontrados.

        Raises:
            HotelRepositoryError: si el repositorio falla.
        """
        logger.info(
            "Buscando hoteles en '%s' del %s al %s (estrellas=%s, amenities=%s)",
            request.destino,
            request.fecha_entrada,
            request.fecha_salida,
            request.estrellas,
            request.amenities,
        )

        disponibilidades = await self._repository.buscar_disponibilidad(
            destino=request.destino,
            fecha_entrada=request.fecha_entrada,
            fecha_salida=request.fecha_salida,
            estrellas=request.estrellas,
            amenities=request.amenities,
        )

        noches = (request.fecha_salida - request.fecha_entrada).days

        hoteles_response: list[HotelDisponibleResponse] = []
        for disp in disponibilidades:
            hoteles_response.append(
                HotelDisponibleResponse(
                    hotel_id=disp.hotel.id,
                    nombre=disp.hotel.nombre,
                    ciudad=disp.hotel.ciudad,
                    pais=disp.hotel.pais,
                    estrellas=disp.hotel.estrellas,
                    amenities=[a.value for a in disp.hotel.amenities],
                    fecha_entrada=disp.fecha_entrada,
                    fecha_salida=disp.fecha_salida,
                    habitaciones_disponibles=disp.habitaciones_disponibles,
                    precio_por_noche=disp.precio_por_noche,
                    moneda=disp.moneda,
                    precio_total=round(disp.precio_por_noche * noches, 2),
                )
            )

        logger.info("Se encontraron %d hoteles disponibles", len(hoteles_response))

        return BuscarHotelesResponse(
            destino=request.destino,
            total_resultados=len(hoteles_response),
            hoteles=hoteles_response,
        )
