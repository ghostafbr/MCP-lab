"""
Infrastructure Layer – Fábrica del servidor MCP.

Construye y configura la instancia del servidor MCP conectándola
al ToolRegistry que contiene todas las herramientas registradas.

El servidor ya no conoce repositorios ni casos de uso concretos.
Toda la composición ocurre en main.py (Composition Root).

Principios aplicados:
  - SRP: este módulo solo crea y configura el Server MCP.
  - DIP: depende del ToolRegistry (abstracción), no de implementaciones.
  - OCP: agregar nuevas herramientas no requiere modificar este módulo.
"""

from __future__ import annotations

from typing import Any

from mcp.server import Server
from mcp.types import TextContent, Tool

from hotel_mcp_server.infrastructure.mcp.registry import ToolRegistry


def create_mcp_server(registry: ToolRegistry) -> Server:
    """
    Fábrica que compone el servidor MCP con el registro de herramientas.

    Args:
        registry: Registro ya poblado con todas las herramientas a exponer.

    Returns:
        Instancia de Server configurada y lista para conectar al transporte.
    """
    server = Server("travel-mcp-server")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        """Devuelve todas las herramientas registradas."""
        return registry.list_tools()

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any] | None) -> list[TextContent]:
        """Despacha la llamada al handler registrado para esa herramienta."""
        return await registry.dispatch(name, arguments)

    return server
