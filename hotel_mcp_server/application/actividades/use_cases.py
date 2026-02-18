"""
Application Layer – Caso de uso: Búsqueda de actividades turísticas.

Orquesta la búsqueda de actividades delegando en el repositorio
inyectado y transformando las entidades de dominio en DTOs de respuesta.

Principios aplicados:
  - SRP: única responsabilidad: orquestar la búsqueda de actividades.
  - DIP: depende de ActividadRepository (abstracción), no de implementaciones.
"""

from __future__ import annotations

import logging

from hotel_mcp_server.application.actividades.dtos import (
    ActividadDisponibleResponse,
    BuscarActividadesRequest,
    BuscarActividadesResponse,
)
from hotel_mcp_server.domain.actividades.repositories import (
    ActividadRepository,
    ActividadRepositoryError,
)

logger = logging.getLogger(__name__)


class SearchActividadesUseCase:
    """
    Caso de uso: Buscar disponibilidad de actividades turísticas.

    Recibe un DTO de petición, delega la consulta al repositorio
    inyectado y devuelve un DTO de respuesta.
    """

    def __init__(self, repository: ActividadRepository) -> None:
        """
        Args:
            repository: Implementación concreta del puerto ActividadRepository,
                        inyectada en tiempo de composición.
        """
        self._repository = repository

    async def execute(self, request: BuscarActividadesRequest) -> BuscarActividadesResponse:
        """
        Ejecuta la búsqueda de actividades disponibles.

        Args:
            request: Datos validados de la petición.

        Returns:
            BuscarActividadesResponse con las actividades encontradas.

        Raises:
            ActividadRepositoryError: si el repositorio falla.
        """
        logger.info(
            "Buscando actividades en '%s' para el %s (categoria=%s, max_precio=%s)",
            request.destino,
            request.fecha,
            request.categoria,
            request.max_precio_por_persona,
        )

        disponibilidades = await self._repository.buscar_actividades(
            destino=request.destino,
            fecha=request.fecha,
            categoria=request.categoria,
            max_precio_por_persona=request.max_precio_por_persona,
        )

        actividades_response: list[ActividadDisponibleResponse] = []
        for disp in disponibilidades:
            actividades_response.append(
                ActividadDisponibleResponse(
                    actividad_id=disp.actividad.id,
                    nombre=disp.actividad.nombre,
                    descripcion=disp.actividad.descripcion,
                    ciudad=disp.actividad.ciudad,
                    pais=disp.actividad.pais,
                    categoria=disp.actividad.categoria.value,
                    duracion_horas=disp.actividad.duracion_horas,
                    nivel_dificultad=disp.actividad.nivel_dificultad.value,
                    idiomas=disp.actividad.idiomas,
                    max_participantes=disp.actividad.max_participantes,
                    fecha=disp.fecha,
                    plazas_disponibles=disp.plazas_disponibles,
                    precio_por_persona=disp.precio_por_persona,
                    moneda=disp.moneda,
                    incluye=disp.incluye,
                    punto_encuentro=disp.punto_encuentro,
                )
            )

        logger.info("Se encontraron %d actividades disponibles", len(actividades_response))

        return BuscarActividadesResponse(
            destino=request.destino,
            fecha=request.fecha,
            total_resultados=len(actividades_response),
            actividades=actividades_response,
        )
