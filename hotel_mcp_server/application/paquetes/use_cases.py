"""
Application Layer – Caso de uso: Búsqueda de paquete de viaje completo.

Orquesta una búsqueda coordinada de vuelos + hoteles + actividades para
un destino y rango de fechas. Devuelve todas las opciones disponibles junto
con el precio mínimo estimado del paquete.

Este es el único caso de uso que combina múltiples repositorios.
Es apropiado en la capa de aplicación porque implementa lógica de negocio
de orquestación (no simple delegación a un repositorio).

Principios aplicados:
  - SRP: única responsabilidad: orquestar la búsqueda de paquete completo.
  - DIP: depende de abstracciones (use cases), no de repositorios concretos.
"""

from __future__ import annotations

import asyncio
import logging

from hotel_mcp_server.application.actividades.dtos import BuscarActividadesRequest
from hotel_mcp_server.application.actividades.use_cases import SearchActividadesUseCase
from hotel_mcp_server.application.hoteles.dtos import BuscarHotelesRequest
from hotel_mcp_server.application.hoteles.use_cases import SearchHotelsUseCase
from hotel_mcp_server.application.paquetes.dtos import (
    BuscarPaqueteRequest,
    BuscarPaqueteResponse,
    ResumenPrecioMinimo,
)
from hotel_mcp_server.application.vuelos.dtos import BuscarVuelosRequest
from hotel_mcp_server.application.vuelos.use_cases import SearchVuelosUseCase

logger = logging.getLogger(__name__)


class SearchPaqueteUseCase:
    """
    Caso de uso: Buscar un paquete de viaje completo (vuelo + hotel + actividades).

    Ejecuta las tres búsquedas en paralelo (asyncio.gather) para minimizar latencia,
    luego combina los resultados y calcula el precio mínimo estimado del paquete.
    """

    def __init__(
        self,
        hotel_use_case: SearchHotelsUseCase,
        vuelo_use_case: SearchVuelosUseCase,
        actividad_use_case: SearchActividadesUseCase,
    ) -> None:
        """
        Args:
            hotel_use_case:    Caso de uso de búsqueda de hoteles.
            vuelo_use_case:    Caso de uso de búsqueda de vuelos.
            actividad_use_case: Caso de uso de búsqueda de actividades.
        """
        self._hoteles = hotel_use_case
        self._vuelos = vuelo_use_case
        self._actividades = actividad_use_case

    async def execute(self, request: BuscarPaqueteRequest) -> BuscarPaqueteResponse:
        """
        Ejecuta la búsqueda de paquete en paralelo.

        Args:
            request: Datos validados de la petición de paquete.

        Returns:
            BuscarPaqueteResponse con todas las opciones disponibles.
        """
        logger.info(
            "Buscando paquete de viaje: %s → %s del %s al %s (%d pasajeros)",
            request.origen,
            request.destino,
            request.fecha_entrada,
            request.fecha_salida,
            request.pasajeros,
        )

        noches = (request.fecha_salida - request.fecha_entrada).days

        hotel_req = BuscarHotelesRequest(
            destino=request.destino,
            fecha_entrada=request.fecha_entrada,
            fecha_salida=request.fecha_salida,
        )
        vuelo_req = BuscarVuelosRequest(
            origen=request.origen,
            destino=request.destino,
            fecha_salida=request.fecha_entrada,
            fecha_regreso=request.fecha_salida,
            pasajeros=request.pasajeros,
        )
        actividad_req = BuscarActividadesRequest(
            destino=request.destino,
            fecha=request.fecha_entrada,
        )

        # Ejecutar las búsquedas en paralelo para mínima latencia
        hoteles_task = self._hoteles.execute(hotel_req)
        vuelos_task = self._vuelos.execute(vuelo_req)

        if request.incluir_actividades:
            hoteles_resp, vuelos_resp, actividades_resp = await asyncio.gather(
                hoteles_task, vuelos_task, self._actividades.execute(actividad_req),
                return_exceptions=True,
            )
            # Si alguna búsqueda falla, devolver lista vacía en lugar de propagar error
            actividades_list = (
                actividades_resp.actividades
                if not isinstance(actividades_resp, Exception)
                else []
            )
            if isinstance(actividades_resp, Exception):
                logger.warning("Error al buscar actividades para paquete: %s", actividades_resp)
        else:
            hoteles_resp, vuelos_resp = await asyncio.gather(
                hoteles_task, vuelos_task, return_exceptions=True,
            )
            actividades_list = []

        hoteles_list = (
            hoteles_resp.hoteles if not isinstance(hoteles_resp, Exception) else []
        )
        vuelos_list = (
            vuelos_resp.vuelos if not isinstance(vuelos_resp, Exception) else []
        )

        if isinstance(hoteles_resp, Exception):
            logger.warning("Error al buscar hoteles para paquete: %s", hoteles_resp)
        if isinstance(vuelos_resp, Exception):
            logger.warning("Error al buscar vuelos para paquete: %s", vuelos_resp)

        # Calcular precio mínimo estimado
        vuelo_min = min((v.precio_por_persona for v in vuelos_list), default=None)
        hotel_min = min((h.precio_por_noche for h in hoteles_list), default=None)

        paquete_minimo = 0.0
        if vuelo_min is not None:
            paquete_minimo += vuelo_min
        if hotel_min is not None:
            paquete_minimo += hotel_min * noches

        precio_minimo = ResumenPrecioMinimo(
            vuelo_minimo_por_persona=vuelo_min,
            hotel_minimo_por_noche=hotel_min,
            noches=noches,
            paquete_minimo_estimado=round(paquete_minimo, 2),
            moneda="USD",
        )

        logger.info(
            "Paquete encontrado: %d vuelos, %d hoteles, %d actividades. Precio mín: $%.2f",
            len(vuelos_list), len(hoteles_list), len(actividades_list), paquete_minimo,
        )

        return BuscarPaqueteResponse(
            origen=request.origen,
            destino=request.destino,
            fecha_entrada=request.fecha_entrada,
            fecha_salida=request.fecha_salida,
            noches=noches,
            pasajeros=request.pasajeros,
            vuelos_disponibles=vuelos_list,
            hoteles_disponibles=hoteles_list,
            actividades_disponibles=actividades_list,
            precio_minimo_estimado=precio_minimo,
            total_opciones={
                "vuelos": len(vuelos_list),
                "hoteles": len(hoteles_list),
                "actividades": len(actividades_list),
            },
        )
