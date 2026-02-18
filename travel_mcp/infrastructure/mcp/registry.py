"""
Infrastructure Layer – MCP tool registry.

The ToolRegistry acts as a tool bus: any product module can register its tools
without modifying existing code (OCP). It decouples the list of available tools
from the MCP server itself.

Principles applied:
  - OCP: new tools are added by registering, without modifying this module.
  - SRP: this module only manages the catalog and dispatch.
  - DIP: the MCP server depends on this abstraction, not on concrete implementations.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from mcp.types import TextContent, Tool

logger = logging.getLogger(__name__)

# Handler type: receives raw MCP arguments, returns a list of TextContent
ToolHandler = Callable[[dict[str, Any]], Awaitable[list[TextContent]]]


class ToolRegistry:
    """
    Centralized MCP tool catalog.

    Stores the definition (Tool) and handler (async function) for each tool.
    The MCP server queries this registry to respond to list_tools and call_tool.

    Usage:
        registry = ToolRegistry()
        registry.register(tool_definition, handler_function)
        # Then pass registry to create_mcp_server(registry)
    """

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}
        self._handlers: dict[str, ToolHandler] = {}

    def register(self, tool: Tool, handler: ToolHandler) -> None:
        """
        Register a tool and its handler.

        Args:
            tool:    MCP tool definition (name, description, schema).
            handler: Async function that executes the tool given a dict of arguments.

        Raises:
            ValueError: if the name is already registered (prevents silent collisions).
        """
        if tool.name in self._tools:
            raise ValueError(
                f"Tool '{tool.name}' is already registered. "
                "Each tool must have a unique name."
            )
        self._tools[tool.name] = tool
        self._handlers[tool.name] = handler
        logger.debug("Tool registered: '%s'", tool.name)

    def list_tools(self) -> list[Tool]:
        """Return all registered tools (for the MCP list_tools handler)."""
        return list(self._tools.values())

    async def dispatch(
        self, name: str, arguments: dict[str, Any] | None
    ) -> list[TextContent]:
        """
        Dispatch a call to the tool registered under the given name.

        Args:
            name:      Tool name.
            arguments: Raw arguments from the MCP protocol.

        Returns:
            List of TextContent with the serialized response.
        """
        if name not in self._handlers:
            logger.warning("Tool '%s' not found in registry", name)
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {
                            "error": f"Tool '{name}' not found",
                            "available_tools": list(self._tools.keys()),
                        },
                        ensure_ascii=False,
                    ),
                )
            ]

        handler = self._handlers[name]
        return await handler(arguments or {})
