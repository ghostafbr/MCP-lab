"""
Infrastructure Layer – Capa de Entrega (FastAPI + Streamable HTTP / SSE).

Configura la aplicación FastAPI y monta **ambos** transportes MCP:

  Streamable HTTP (moderno – recomendado):
    - GET|POST|DELETE /mcp  → Endpoint único que gestiona sesiones,
                               mensajes JSON-RPC y SSE en un solo path.

  SSE legacy (compatibilidad):
    - GET  /sse       → Establece la conexión SSE
    - POST /messages  → Recibe mensajes JSON-RPC

Principios aplicados:
  - SRP: Este módulo solo se encarga del transporte HTTP.
  - DIP: Recibe el Server MCP ya compuesto desde la fábrica.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.responses import Response

logger = logging.getLogger(__name__)


def create_app(mcp_server: Server) -> FastAPI:
    """
    Construye la aplicación FastAPI con los transportes MCP montados.

    Args:
        mcp_server: Servidor MCP completamente configurado.

    Returns:
        Instancia de FastAPI lista para ejecutar con uvicorn.
    """

    # ─── Transporte Streamable HTTP (moderno) ────────────────────────────
    session_manager = StreamableHTTPSessionManager(
        app=mcp_server,
        json_response=False,
        stateless=False,
    )

    # ─── Transporte SSE legacy ───────────────────────────────────────────
    sse_transport = SseServerTransport("/messages")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Ciclo de vida: inicia el task group del session manager."""
        logger.info("Travel MCP Server iniciando...")
        logger.info("   Streamable HTTP:    /mcp  (GET|POST|DELETE)")
        logger.info("   SSE legacy:         /sse  (GET) + /messages (POST)")
        logger.info("   Health check:       /health")
        async with session_manager.run():
            yield
        logger.info("Travel MCP Server detenido.")

    app = FastAPI(
        title="Travel MCP Server",
        description="Servidor MCP para búsqueda de vuelos, hoteles, actividades y paquetes de viaje",
        version="2.0.0",
        lifespan=lifespan,
    )

    # ─── Middleware CORS (permite conectar desde cualquier cliente MCP) ───
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["mcp-session-id"],
    )

    # ─── Middleware de manejo de errores global ──────────────────────────
    @app.middleware("http")
    async def error_handling_middleware(request: Request, call_next) -> Response:
        """
        Captura excepciones no manejadas y devuelve respuestas JSON
        compatibles con el protocolo.
        """
        try:
            response = await call_next(request)
            return response
        except Exception as exc:
            logger.exception(
                "Error no manejado en la petición %s %s",
                request.method,
                request.url.path,
            )
            return JSONResponse(
                status_code=500,
                content={
                    "jsonrpc": "2.0",
                    "error": {
                        "code": -32603,
                        "message": "Error interno del servidor",
                        "data": str(exc),
                    },
                    "id": None,
                },
            )

    # ─── Endpoint Streamable HTTP (moderno) ──────────────────────────────
    @app.api_route("/mcp", methods=["GET", "POST", "DELETE"])
    async def mcp_endpoint(request: Request) -> Response:
        """
        Endpoint único Streamable HTTP del protocolo MCP.

        Maneja internamente:
          - POST  → Mensajes JSON-RPC (initialize, tools/call, etc.)
          - GET   → Stream SSE para notificaciones server→client
          - DELETE → Terminar sesión
        """
        await session_manager.handle_request(
            request.scope, request.receive, request._send  # type: ignore[arg-type]
        )
        # El session manager ya envió la respuesta vía ASGI
        return Response()

    # ─── Endpoints SSE legacy ────────────────────────────────────────────
    @app.get("/sse")
    async def sse_endpoint(request: Request) -> Response:
        """Establece la conexión SSE (transporte legacy)."""
        logger.info(
            "Nueva conexión SSE desde %s",
            request.client.host if request.client else "unknown",
        )
        async with sse_transport.connect_sse(
            request.scope, request.receive, request._send  # type: ignore[arg-type]
        ) as streams:
            await mcp_server.run(
                streams[0],
                streams[1],
                mcp_server.create_initialization_options(),
            )
        return Response()

    @app.post("/messages")
    async def messages_endpoint(request: Request) -> Response:
        """Recibe mensajes JSON-RPC (transporte SSE legacy)."""
        logger.debug("Mensaje recibido en /messages")
        response = await sse_transport.handle_post_message(
            request.scope, request.receive, request._send  # type: ignore[arg-type]
        )
        return Response() if response is None else response

    # ─── Health check ────────────────────────────────────────────────────
    @app.get("/health")
    async def health_check() -> dict:
        """Endpoint de verificación de salud del servidor."""
        return {
            "status": "healthy",
            "server": "travel-mcp-server",
            "version": "2.0.0",
            "transports": ["streamable-http", "sse"],
        }

    return app
