"""
Infrastructure Layer – Herramientas MCP del producto Vuelos.

Registra la herramienta `buscar_vuelos` en el ToolRegistry.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from hotel_mcp_server.application.vuelos.dtos import BuscarVuelosRequest
from hotel_mcp_server.application.vuelos.use_cases import SearchVuelosUseCase
from hotel_mcp_server.domain.vuelos.repositories import VueloRepositoryError
from hotel_mcp_server.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)

# ─── JSON Schema ─────────────────────────────────────────────────────────────

_BUSCAR_VUELOS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "origen": {
            "type": "string",
            "description": "Ciudad o código IATA de origen (ej: 'Madrid', 'MAD')",
            "minLength": 2,
            "maxLength": 100,
        },
        "destino": {
            "type": "string",
            "description": "Ciudad o código IATA de destino (ej: 'Cancún', 'CUN')",
            "minLength": 2,
            "maxLength": 100,
        },
        "fecha_salida": {
            "type": "string",
            "format": "date",
            "description": "Fecha de salida en formato YYYY-MM-DD",
        },
        "fecha_regreso": {
            "type": "string",
            "format": "date",
            "description": "Fecha de regreso para vuelo de ida y vuelta (YYYY-MM-DD). Opcional.",
        },
        "pasajeros": {
            "type": "integer",
            "minimum": 1,
            "maximum": 9,
            "description": "Número de pasajeros (1-9). Por defecto 1.",
        },
        "clase": {
            "type": "string",
            "enum": ["economica", "ejecutiva", "primera"],
            "description": "Clase de servicio deseada. Opcional (devuelve todas las clases si no se especifica).",
        },
    },
    "required": ["origen", "destino", "fecha_salida"],
}

_BUSCAR_VUELOS_TOOL = Tool(
    name="buscar_vuelos",
    description=(
        "Busca vuelos disponibles entre un origen y un destino para la fecha indicada. "
        "Permite buscar vuelos de ida o de ida y vuelta, filtrar por clase de servicio "
        "y especificar el número de pasajeros. "
        "Devuelve vuelos con aerolínea, horarios, duración, precio total y disponibilidad."
    ),
    inputSchema=_BUSCAR_VUELOS_SCHEMA,
)


def register_vuelo_tools(registry: ToolRegistry, use_case: SearchVuelosUseCase) -> None:
    """
    Registra las herramientas MCP de vuelos en el registry.

    Args:
        registry: Registro centralizado de herramientas.
        use_case: Caso de uso de búsqueda de vuelos, ya construido e inyectado.
    """

    async def _buscar_vuelos_handler(arguments: dict[str, Any]) -> list[TextContent]:
        """Handler de la herramienta buscar_vuelos."""
        try:
            request = BuscarVuelosRequest(**arguments)
        except Exception as exc:
            logger.warning("Error de validación en buscar_vuelos: %s", exc)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Parámetros de entrada inválidos", "detalle": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]

        try:
            response = await use_case.execute(request)
        except VueloRepositoryError as exc:
            logger.error("Error del repositorio de vuelos: %s", exc)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Error al consultar disponibilidad de vuelos", "detalle": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]
        except Exception as exc:
            logger.exception("Error inesperado en buscar_vuelos")
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Error interno del servidor", "detalle": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]

        return [TextContent(type="text", text=response.model_dump_json(indent=2))]

    registry.register(_BUSCAR_VUELOS_TOOL, _buscar_vuelos_handler)
    logger.info("Herramienta 'buscar_vuelos' registrada.")
