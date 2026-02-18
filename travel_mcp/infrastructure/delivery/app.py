"""
Infrastructure Layer – HTTP delivery (FastAPI + Streamable HTTP).

Configures the FastAPI application and mounts the Streamable HTTP transport:

  Streamable HTTP (modern – recommended):
    - GET | POST | DELETE /mcp → Single endpoint managing sessions,
                                  JSON-RPC messages and SSE in one path.

Principles applied:
  - SRP: this module is only responsible for the HTTP transport.
  - DIP: receives the already-composed MCP Server from the factory.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mcp.server import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.responses import Response

logger = logging.getLogger(__name__)


def create_app(mcp_server: Server) -> FastAPI:
    """
    Build the FastAPI application with the MCP transport mounted.

    Args:
        mcp_server: Fully configured MCP server.

    Returns:
        FastAPI instance ready to run with uvicorn.
    """

    # ─── Streamable HTTP transport ────────────────────────────────────────
    session_manager = StreamableHTTPSessionManager(
        app=mcp_server,
        json_response=False,
        stateless=False,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Lifecycle: start the session manager task group."""
        logger.info("Travel MCP Platform starting...")
        logger.info("   Streamable HTTP: /mcp  (GET | POST | DELETE)")
        logger.info("   Health check:    /health")
        async with session_manager.run():
            yield
        logger.info("Travel MCP Platform stopped.")

    app = FastAPI(
        title="Travel MCP Platform",
        description="MCP server for searching flights, hotels, activities and travel packages",
        version="2.0.0",
        lifespan=lifespan,
    )

    # ─── CORS middleware (allows connection from any MCP client) ──────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["mcp-session-id"],
    )

    # ─── Global error handling middleware ─────────────────────────────────
    @app.middleware("http")
    async def error_handling_middleware(request: Request, call_next) -> Response:
        """
        Catches unhandled exceptions and returns JSON responses
        compatible with the MCP protocol.
        """
        try:
            response = await call_next(request)
            return response
        except Exception as exc:
            logger.exception(
                "Unhandled error in request %s %s",
                request.method,
                request.url.path,
            )
            return JSONResponse(
                status_code=500,
                content={
                    "jsonrpc": "2.0",
                    "error": {
                        "code": -32603,
                        "message": "Internal server error",
                        "data": str(exc),
                    },
                    "id": None,
                },
            )

    # ─── Streamable HTTP endpoint ─────────────────────────────────────────
    @app.api_route("/mcp", methods=["GET", "POST", "DELETE"])
    async def mcp_endpoint(request: Request) -> Response:
        """
        Single Streamable HTTP endpoint for the MCP protocol.

        Handles internally:
          - POST  → JSON-RPC messages (initialize, tools/call, etc.)
          - GET   → SSE stream for server→client notifications
          - DELETE → Terminate session
        """
        await session_manager.handle_request(
            request.scope, request.receive, request._send  # type: ignore[arg-type]
        )
        # The session manager already sent the response via ASGI
        return Response()

    # ─── Health check ─────────────────────────────────────────────────────
    @app.get("/health")
    async def health_check() -> dict:
        """Server health check endpoint."""
        return {
            "status": "healthy",
            "server": "travel-mcp-platform",
            "version": "2.0.0",
            "transport": "streamable-http",
        }

    return app
