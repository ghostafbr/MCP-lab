# Hotel Availability MCP Server

Servidor MCP (Model Context Protocol) para búsqueda de disponibilidad de hoteles, implementado con **Clean Architecture**, principios **SOLID** y transporte **SSE** (Server-Sent Events).

## Arquitectura

```
hotel_mcp_server/
│
├── domain/                         # 🔵 DOMINIO (núcleo)
│   ├── entities.py                 #    Entidades: Hotel, Disponibilidad, Amenity
│   └── repositories.py            #    Puertos: HotelRepository (interfaz abstracta)
│
├── application/                    # 🟢 APLICACIÓN (casos de uso)
│   ├── dtos.py                     #    DTOs: BuscarHotelesRequest/Response
│   └── use_cases.py                #    SearchHotelsUseCase
│
├── infrastructure/                 # 🟠 INFRAESTRUCTURA (adaptadores)
│   ├── repositories/
│   │   └── hotel_api_repository.py #    MockHotelRepository + HttpHotelRepository
│   ├── mcp/
│   │   ├── tools.py                #    Herramienta MCP: buscar_hoteles
│   │   └── server.py               #    Fábrica del servidor MCP
│   └── delivery/
│       └── app.py                  #    FastAPI + SSE Transport (/sse, /messages)
│
├── config.py                       #    Configuración (pydantic-settings)
└── main.py                         #    Punto de entrada (Composition Root)
```

## Flujo de una petición

```
Cliente MCP (IA)
    │
    ├─ GET /sse          → Conecta vía Server-Sent Events
    └─ POST /messages    → Envía JSON-RPC: tools/call "buscar_hoteles"
         │
         ▼
    FastAPI + SseServerTransport
         │
         ▼
    MCP Server (tools.py) ──→ Valida con Pydantic (BuscarHotelesRequest)
         │
         ▼
    SearchHotelsUseCase ──→ HotelRepository (interfaz)
         │                           │
         │                    ┌──────┴──────┐
         │                    ▼              ▼
         │              MockRepo        HttpRepo (httpx)
         │              (demo)          (API real)
         ▼
    BuscarHotelesResponse ──→ JSON via SSE al cliente
```

## Principios SOLID aplicados

| Principio | Aplicación |
|-----------|-----------|
| **SRP** | Cada módulo tiene una única responsabilidad: tools.py solo registra herramientas, app.py solo maneja transporte HTTP, use_cases.py solo orquesta lógica. |
| **OCP** | Se pueden añadir nuevos repositorios (Redis, GraphQL, etc.) sin modificar el caso de uso. |
| **LSP** | `MockHotelRepository` y `HttpHotelRepository` son intercambiables; ambos cumplen el contrato `HotelRepository`. |
| **ISP** | La interfaz `HotelRepository` es pequeña y cohesiva (un solo método). |
| **DIP** | `SearchHotelsUseCase` depende de `HotelRepository` (abstracción), no de implementaciones concretas. La composición ocurre en `main.py`. |

## Instalación y Ejecución

### Requisitos previos
- Python 3.11+
- Windows 11 (compatible; sin dependencias de Unix)

### Pasos

```powershell
# 1. Crear entorno virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar el servidor
python -m hotel_mcp_server.main
```

El servidor se levantará en `http://127.0.0.1:8000` con los endpoints:

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/sse` | GET | Conexión SSE para clientes MCP |
| `/messages` | POST | Recepción de mensajes JSON-RPC |
| `/health` | GET | Health check |

### Variables de entorno

| Variable | Default | Descripción |
|----------|---------|-------------|
| `HOTEL_MCP_HOST` | `127.0.0.1` | Host de escucha |
| `HOTEL_MCP_PORT` | `8000` | Puerto de escucha |
| `HOTEL_MCP_LOG_LEVEL` | `INFO` | Nivel de log |
| `HOTEL_MCP_USE_MOCK` | `true` | Usar datos mock |
| `HOTEL_MCP_API_BASE_URL` | `https://api.example.com` | URL de API real |
| `HOTEL_MCP_API_KEY` | *(vacío)* | API key para API real |

## Configuración en un cliente MCP

Ejemplo de configuración para conectar desde un cliente MCP (como Claude Desktop o VS Code):

```json
{
  "mcpServers": {
    "hotel-availability": {
      "url": "http://127.0.0.1:8000/sse"
    }
  }
}
```

## Herramienta disponible: `buscar_hoteles`

**Parámetros:**

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `destino` | string | ✅ | Ciudad o región (ej: "Cancún") |
| `fecha_entrada` | date | ✅ | Fecha check-in (YYYY-MM-DD) |
| `fecha_salida` | date | ✅ | Fecha check-out (YYYY-MM-DD) |
| `estrellas` | int (1-5) | ❌ | Categoría de estrellas |
| `amenities` | string[] | ❌ | Amenidades deseadas |

**Ejemplo de respuesta:**

```json
{
  "destino": "Cancún",
  "total_resultados": 2,
  "hoteles": [
    {
      "hotel_id": "a1b2c3",
      "nombre": "Hotel Sol Caribe",
      "ciudad": "Cancún",
      "pais": "México",
      "estrellas": 5,
      "amenities": ["wifi", "piscina", "spa", "restaurante", "bar"],
      "fecha_entrada": "2026-03-01",
      "fecha_salida": "2026-03-05",
      "habitaciones_disponibles": 8,
      "precio_por_noche": 320.50,
      "moneda": "USD",
      "precio_total": 1282.00
    }
  ]
}
```
