"""
Infrastructure Layer – Herramienta MCP del producto Paquetes.

Registra la herramienta `buscar_paquete_viaje` en el ToolRegistry.
Esta herramienta orquesta búsquedas de vuelos + hoteles + actividades
en una sola llamada, ofreciendo al modelo de IA una vista completa del viaje.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from hotel_mcp_server.application.paquetes.dtos import BuscarPaqueteRequest
from hotel_mcp_server.application.paquetes.use_cases import SearchPaqueteUseCase
from hotel_mcp_server.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)

# ─── JSON Schema ─────────────────────────────────────────────────────────────

_BUSCAR_PAQUETE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "origen": {
            "type": "string",
            "description": "Ciudad de origen del viajero para el vuelo (ej: 'Madrid', 'Bogotá')",
            "minLength": 2,
            "maxLength": 100,
        },
        "destino": {
            "type": "string",
            "description": "Ciudad o destino del viaje (ej: 'Cancún', 'Lima', 'Buenos Aires')",
            "minLength": 2,
            "maxLength": 100,
        },
        "fecha_entrada": {
            "type": "string",
            "format": "date",
            "description": "Fecha de llegada al destino / check-in del hotel (YYYY-MM-DD)",
        },
        "fecha_salida": {
            "type": "string",
            "format": "date",
            "description": "Fecha de salida del destino / check-out del hotel (YYYY-MM-DD)",
        },
        "pasajeros": {
            "type": "integer",
            "minimum": 1,
            "maximum": 9,
            "description": "Número de pasajeros. Por defecto 1.",
        },
        "incluir_actividades": {
            "type": "boolean",
            "description": "Si se incluyen actividades turísticas en los resultados. Por defecto true.",
        },
    },
    "required": ["origen", "destino", "fecha_entrada", "fecha_salida"],
}

_BUSCAR_PAQUETE_TOOL = Tool(
    name="buscar_paquete_viaje",
    description=(
        "Busca en paralelo vuelos, hoteles y actividades para un viaje completo. "
        "Combina los resultados en una sola respuesta con vuelos disponibles, "
        "hoteles en el destino, actividades turísticas y el precio mínimo estimado del paquete. "
        "Ideal para planificar un viaje completo en una sola consulta."
    ),
    inputSchema=_BUSCAR_PAQUETE_SCHEMA,
)


def register_paquete_tools(registry: ToolRegistry, use_case: SearchPaqueteUseCase) -> None:
    """
    Registra la herramienta MCP de paquetes en el registry.

    Args:
        registry: Registro centralizado de herramientas.
        use_case: Caso de uso de búsqueda de paquete, ya construido e inyectado.
    """

    async def _buscar_paquete_handler(arguments: dict[str, Any]) -> list[TextContent]:
        """Handler de la herramienta buscar_paquete_viaje."""
        try:
            request = BuscarPaqueteRequest(**arguments)
        except Exception as exc:
            logger.warning("Error de validación en buscar_paquete_viaje: %s", exc)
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
        except Exception as exc:
            logger.exception("Error inesperado en buscar_paquete_viaje")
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

    registry.register(_BUSCAR_PAQUETE_TOOL, _buscar_paquete_handler)
    logger.info("Herramienta 'buscar_paquete_viaje' registrada.")
