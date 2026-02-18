"""
Infrastructure Layer – MCP server factory.

Builds and configures the MCP server instance, connecting it to the
ToolRegistry that holds all registered tools.

The server no longer knows about concrete repositories or use cases.
All composition happens in main.py (Composition Root).

Principles applied:
  - SRP: this module only creates and configures the MCP Server.
  - DIP: depends on ToolRegistry (abstraction), not on implementations.
  - OCP: adding new tools does not require modifying this module.
"""

from __future__ import annotations

from typing import Any

from mcp.server import Server
from mcp.types import TextContent, Tool

from travel_mcp.infrastructure.mcp.registry import ToolRegistry


def create_mcp_server(registry: ToolRegistry) -> Server:
    """
    Factory that composes the MCP server with the tool registry.

    Args:
        registry: Registry already populated with all tools to expose.

    Returns:
        Configured Server instance ready to connect to a transport.
    """
    server = Server("travel-mcp-platform")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        """Return all registered tools."""
        return registry.list_tools()

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any] | None) -> list[TextContent]:
        """Dispatch the call to the handler registered for that tool."""
        return await registry.dispatch(name, arguments)

    return server
