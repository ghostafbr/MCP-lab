"""
Infrastructure Layer – Registro de herramientas MCP.

El ToolRegistry actúa como un bus de herramientas: cualquier módulo
de producto puede registrar sus herramientas sin modificar código existente.
Desacopla la lista de herramientas disponibles del servidor MCP.

Principios aplicados:
  - OCP: nuevas herramientas se agregan registrándose, sin modificar este módulo.
  - SRP: este módulo solo gestiona el catálogo y el despacho.
  - DIP: el servidor MCP depende de esta abstracción, no de implementaciones concretas.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from mcp.types import TextContent, Tool

logger = logging.getLogger(__name__)

# Tipo del handler: recibe argumentos crudos del MCP, devuelve lista de TextContent
ToolHandler = Callable[[dict[str, Any]], Awaitable[list[TextContent]]]


class ToolRegistry:
    """
    Catálogo centralizado de herramientas MCP.

    Almacena la definición (Tool) y el handler (función async) de cada
    herramienta. El servidor MCP consulta este registro para responder
    a list_tools y call_tool.

    Uso:
        registry = ToolRegistry()
        registry.register(tool_definition, handler_function)
        # Luego pasar registry a create_mcp_server(registry)
    """

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}
        self._handlers: dict[str, ToolHandler] = {}

    def register(self, tool: Tool, handler: ToolHandler) -> None:
        """
        Registra una herramienta y su handler.

        Args:
            tool:    Definición MCP de la herramienta (nombre, descripción, schema).
            handler: Función async que ejecuta la herramienta dado un dict de argumentos.

        Raises:
            ValueError: si el nombre ya está registrado (evita colisiones silenciosas).
        """
        if tool.name in self._tools:
            raise ValueError(
                f"La herramienta '{tool.name}' ya está registrada. "
                "Cada herramienta debe tener un nombre único."
            )
        self._tools[tool.name] = tool
        self._handlers[tool.name] = handler
        logger.debug("Herramienta registrada: '%s'", tool.name)

    def list_tools(self) -> list[Tool]:
        """Devuelve todas las herramientas registradas (para list_tools del MCP)."""
        return list(self._tools.values())

    async def dispatch(
        self, name: str, arguments: dict[str, Any] | None
    ) -> list[TextContent]:
        """
        Despacha una llamada a la herramienta registrada con ese nombre.

        Args:
            name:      Nombre de la herramienta.
            arguments: Argumentos crudos del protocolo MCP.

        Returns:
            Lista de TextContent con la respuesta serializada.
        """
        if name not in self._handlers:
            logger.warning("Herramienta '%s' no encontrada en el registro", name)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {
                            "error": f"Herramienta '{name}' no encontrada",
                            "herramientas_disponibles": list(self._tools.keys()),
                        },
                        ensure_ascii=False,
                    ),
                )
            ]

        handler = self._handlers[name]
        return await handler(arguments or {})
