"""
Application Layer – Caso de uso: Búsqueda de vuelos.

Orquesta la búsqueda de disponibilidad de vuelos delegando en el repositorio
inyectado y transformando las entidades de dominio en DTOs de respuesta.

Principios aplicados:
  - SRP: única responsabilidad: orquestar la búsqueda de vuelos.
  - DIP: depende de VueloRepository (abstracción), no de implementaciones.
"""

from __future__ import annotations

import logging

from hotel_mcp_server.application.vuelos.dtos import (
    BuscarVuelosRequest,
    BuscarVuelosResponse,
    VueloDisponibleResponse,
)
from hotel_mcp_server.domain.vuelos.repositories import VueloRepository, VueloRepositoryError

logger = logging.getLogger(__name__)


class SearchVuelosUseCase:
    """
    Caso de uso: Buscar disponibilidad de vuelos.

    Recibe un DTO de petición, delega la consulta al repositorio
    inyectado y devuelve un DTO de respuesta.
    """

    def __init__(self, repository: VueloRepository) -> None:
        """
        Args:
            repository: Implementación concreta del puerto VueloRepository,
                        inyectada en tiempo de composición.
        """
        self._repository = repository

    async def execute(self, request: BuscarVuelosRequest) -> BuscarVuelosResponse:
        """
        Ejecuta la búsqueda de vuelos disponibles.

        Args:
            request: Datos validados de la petición.

        Returns:
            BuscarVuelosResponse con los vuelos encontrados.

        Raises:
            VueloRepositoryError: si el repositorio falla.
        """
        logger.info(
            "Buscando vuelos de '%s' a '%s' para el %s (pasajeros=%d, clase=%s)",
            request.origen,
            request.destino,
            request.fecha_salida,
            request.pasajeros,
            request.clase,
        )

        disponibilidades = await self._repository.buscar_vuelos(
            origen=request.origen,
            destino=request.destino,
            fecha_salida=request.fecha_salida,
            fecha_regreso=request.fecha_regreso,
            pasajeros=request.pasajeros,
            clase=request.clase,
        )

        vuelos_response: list[VueloDisponibleResponse] = []
        for disp in disponibilidades:
            vuelos_response.append(
                VueloDisponibleResponse(
                    vuelo_id=disp.vuelo.id,
                    numero_vuelo=disp.vuelo.numero_vuelo,
                    aerolinea=disp.vuelo.aerolinea,
                    origen=disp.vuelo.origen,
                    codigo_origen=disp.vuelo.codigo_origen,
                    destino=disp.vuelo.destino,
                    codigo_destino=disp.vuelo.codigo_destino,
                    fecha_salida=disp.fecha_salida,
                    fecha_llegada=disp.fecha_llegada,
                    duracion_minutos=disp.vuelo.duracion_minutos,
                    tipo=disp.vuelo.tipo.value,
                    escalas=disp.vuelo.escalas,
                    clase=disp.clase.value,
                    asientos_disponibles=disp.asientos_disponibles,
                    precio_por_persona=disp.precio_por_persona,
                    precio_total=round(disp.precio_por_persona * request.pasajeros, 2),
                    moneda=disp.moneda,
                    equipaje_incluido=disp.equipaje_incluido,
                    cancelacion_gratuita=disp.cancelacion_gratuita,
                )
            )

        logger.info("Se encontraron %d vuelos disponibles", len(vuelos_response))

        return BuscarVuelosResponse(
            origen=request.origen,
            destino=request.destino,
            fecha_salida=request.fecha_salida,
            fecha_regreso=request.fecha_regreso,
            pasajeros=request.pasajeros,
            total_resultados=len(vuelos_response),
            vuelos=vuelos_response,
        )
