"""
Infrastructure Layer – Herramientas MCP del producto Hoteles.

Registra la herramienta `buscar_hoteles` en el ToolRegistry.
Actúa como adaptador entre el protocolo MCP y el caso de uso de búsqueda.

Principios aplicados:
  - SRP: este módulo solo registra y mapea la tool de hoteles.
  - DIP: recibe el caso de uso ya construido (inyectado desde main.py).
  - OCP: añadir herramientas no requiere modificar este módulo.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from hotel_mcp_server.application.hoteles.dtos import BuscarHotelesRequest
from hotel_mcp_server.application.hoteles.use_cases import SearchHotelsUseCase
from hotel_mcp_server.domain.hoteles.repositories import HotelRepositoryError
from hotel_mcp_server.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)

# ─── JSON Schema de la herramienta ──────────────────────────────────────────

_BUSCAR_HOTELES_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "destino": {
            "type": "string",
            "description": "Ciudad o región de destino (ej: 'Cancún', 'Madrid')",
            "minLength": 2,
            "maxLength": 100,
        },
        "fecha_entrada": {
            "type": "string",
            "format": "date",
            "description": "Fecha de check-in en formato YYYY-MM-DD",
        },
        "fecha_salida": {
            "type": "string",
            "format": "date",
            "description": "Fecha de check-out en formato YYYY-MM-DD",
        },
        "estrellas": {
            "type": "integer",
            "minimum": 1,
            "maximum": 5,
            "description": "Filtrar por categoría de estrellas (1-5). Opcional.",
        },
        "amenities": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": [
                    "wifi", "piscina", "gimnasio", "estacionamiento",
                    "restaurante", "spa", "bar", "aire_acondicionado",
                    "desayuno_incluido", "pet_friendly",
                ],
            },
            "description": "Lista de amenidades deseadas. Opcional.",
        },
    },
    "required": ["destino", "fecha_entrada", "fecha_salida"],
}

_BUSCAR_HOTELES_TOOL = Tool(
    name="buscar_hoteles",
    description=(
        "Busca hoteles disponibles en un destino para las fechas indicadas. "
        "Permite filtrar por categoría de estrellas y amenidades. "
        "Devuelve una lista de hoteles con precios, disponibilidad y detalles."
    ),
    inputSchema=_BUSCAR_HOTELES_SCHEMA,
)


def register_hotel_tools(registry: ToolRegistry, use_case: SearchHotelsUseCase) -> None:
    """
    Registra las herramientas MCP de hoteles en el registry.

    Args:
        registry: Registro centralizado de herramientas.
        use_case: Caso de uso de búsqueda de hoteles, ya construido e inyectado.
    """

    async def _buscar_hoteles_handler(arguments: dict[str, Any]) -> list[TextContent]:
        """Handler de la herramienta buscar_hoteles."""
        try:
            request = BuscarHotelesRequest(**arguments)
        except Exception as exc:
            logger.warning("Error de validación en buscar_hoteles: %s", exc)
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
        except HotelRepositoryError as exc:
            logger.error("Error del repositorio de hoteles: %s", exc)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {"error": "Error al consultar disponibilidad de hoteles", "detalle": str(exc)},
                        ensure_ascii=False,
                    ),
                )
            ]
        except Exception as exc:
            logger.exception("Error inesperado en buscar_hoteles")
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

    registry.register(_BUSCAR_HOTELES_TOOL, _buscar_hoteles_handler)
    logger.info("Herramienta 'buscar_hoteles' registrada.")
