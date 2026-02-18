"""
Infrastructure Layer – Herramientas MCP del producto Actividades.

Registra la herramienta `buscar_actividades` en el ToolRegistry.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from hotel_mcp_server.application.actividades.dtos import BuscarActividadesRequest
from hotel_mcp_server.application.actividades.use_cases import SearchActividadesUseCase
from hotel_mcp_server.domain.actividades.repositories import ActividadRepositoryError
from hotel_mcp_server.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)

# ─── JSON Schema ─────────────────────────────────────────────────────────────

_BUSCAR_ACTIVIDADES_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "destino": {
            "type": "string",
            "description": "Ciudad o región de destino (ej: 'Cancún', 'Bogotá', 'Lima')",
            "minLength": 2,
            "maxLength": 100,
        },
        "fecha": {
            "type": "string",
            "format": "date",
            "description": "Fecha de realización de la actividad (YYYY-MM-DD)",
        },
        "categoria": {
            "type": "string",
            "enum": [
                "tour_cultural", "aventura", "gastronomia",
                "naturaleza", "deporte_acuatico", "bienestar",
            ],
            "description": "Filtrar por categoría de actividad. Opcional.",
        },
        "max_precio_por_persona": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Precio máximo por persona en USD. Opcional.",
        },
    },
    "required": ["destino", "fecha"],
}

_BUSCAR_ACTIVIDADES_TOOL = Tool(
    name="buscar_actividades",
    description=(
        "Busca actividades y tours turísticos disponibles en un destino para una fecha. "
        "Incluye tours culturales, aventura, gastronomía, naturaleza, deportes acuáticos y bienestar. "
        "Permite filtrar por categoría y precio máximo por persona. "
        "Devuelve actividades con descripción, duración, nivel de dificultad, precio y qué incluye."
    ),
    inputSchema=_BUSCAR_ACTIVIDADES_SCHEMA,
)


def register_actividad_tools(
    registry: ToolRegistry, use_case: SearchActividadesUseCase
) -> None:
    """
    Registra las herramientas MCP de actividades en el registry.

    Args:
        registry: Registro centralizado de herramientas.
        use_case: Caso de uso de búsqueda de actividades, ya construido e inyectado.
    """

    async def _buscar_actividades_handler(arguments: dict[str, Any]) -> list[TextContent]:
        """Handler de la herramienta buscar_actividades."""
        try:
            request = BuscarActividadesRequest(**arguments)
        except Exception as exc:
            logger.warning("Error de validación en buscar_actividades: %s", exc)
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
        except ActividadRepositoryError as exc:
            logger.error("Error del repositorio de actividades: %s", exc)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Error al consultar actividades", "detalle": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]
        except Exception as exc:
            logger.exception("Error inesperado en buscar_actividades")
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

    registry.register(_BUSCAR_ACTIVIDADES_TOOL, _buscar_actividades_handler)
    logger.info("Herramienta 'buscar_actividades' registrada.")
