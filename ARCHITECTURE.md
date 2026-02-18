# Big Picture: Arquitectura del Sistema
## Hotel Availability MCP Server

**Versión:** 1.0.0 · **Fecha:** Febrero 2026 · **Stack:** Python 3.11+ · FastAPI · MCP SDK

---

## 1. Vista de Alto Nivel: El Ecosistema Completo

```
╔══════════════════════════════════════════════════════════════════════════════════════╗
║                              ECOSISTEMA MCP                                          ║
╠══════════════════════════════════════════════════════════════════════════════════════╣
║                                                                                      ║
║   ┌─────────────────────┐         JSON-RPC 2.0          ┌─────────────────────────┐ ║
║   │    CLIENTES MCP     │◄────────────────────────────►│    HOTEL AVAILABILITY   │ ║
║   │                     │                               │      MCP SERVER         │ ║
║   │  • Claude Desktop   │         HTTP / SSE            │                         │ ║
║   │  • MCP Inspector    │    ┌────────────────────┐     │  ┌─────────────────┐   │ ║
║   │  • VS Code + Claude │    │   TRANSPORTES      │     │  │  buscar_hoteles │   │ ║
║   │  • Apps custom      │    │                    │     │  │      TOOL       │   │ ║
║   │                     │    │  /mcp  (POST/GET)  │     │  └─────────────────┘   │ ║
║   └─────────────────────┘    │  /sse  (GET)       │     │                         │ ║
║                              │  /messages (POST)  │     └─────────────────────────┘ ║
║                              └────────────────────┘                │                ║
║                                                                     ▼                ║
║                                                     ┌──────────────────────────────┐ ║
║                                                     │      REPOSITORIOS DE DATOS   │ ║
║                                                     │                              │ ║
║                                                     │  ┌──────────┐ ┌──────────┐  │ ║
║                                                     │  │   MOCK   │ │  HTTP    │  │ ║
║                                                     │  │ (8 hoteles│ │  API    │  │ ║
║                                                     │  │  en mem) │ │ externa │  │ ║
║                                                     │  └──────────┘ └──────────┘  │ ║
║                                                     └──────────────────────────────┘ ║
╚══════════════════════════════════════════════════════════════════════════════════════╝
```

---

## 2. Clean Architecture: Las 3 Capas

```
╔══════════════════════════════════════════════════════════════════════════════════╗
║              CLEAN ARCHITECTURE — Las dependencias siempre apuntan HACIA ADENTRO ║
╠══════════════════════════════════════════════════════════════════════════════════╣
║                                                                                  ║
║     ┌─────────────────────────────────────────────────────────────────────┐     ║
║     │                  3. INFRAESTRUCTURA (Outermost)                      │     ║
║     │   FastAPI · uvicorn · httpx · MCP SDK · Pydantic-settings           │     ║
║     │                                                                       │     ║
║     │   ┌─────────────────────────────────────────────────────────────┐   │     ║
║     │   │               2. APLICACIÓN (Middle)                         │   │     ║
║     │   │         Use Cases · DTOs · Pydantic (validación)             │   │     ║
║     │   │                                                               │   │     ║
║     │   │   ┌─────────────────────────────────────────────────────┐   │   │     ║
║     │   │   │               1. DOMINIO (Innermost)                  │   │   │     ║
║     │   │   │         Entities · Repository (ABC) · Exceptions      │   │   │     ║
║     │   │   │                                                       │   │   │     ║
║     │   │   │   Hotel · Disponibilidad · Amenity · HotelRepository  │   │   │     ║
║     │   │   │                                                       │   │   │     ║
║     │   │   │         SIN dependencias externas. Solo Python stdlib  │   │   │     ║
║     │   │   └─────────────────────────────────────────────────────┘   │   │     ║
║     │   │                                                               │   │     ║
║     │   │   BuscarHotelesRequest → SearchHotelsUseCase → BuscarHotelesResponse  ║
║     │   └─────────────────────────────────────────────────────────────┘   │     ║
║     │                                                                       │     ║
║     │   MockHotelRepo · HttpHotelRepo · MCP Tools · FastAPI App · Config   │     ║
║     └─────────────────────────────────────────────────────────────────────┘     ║
║                                                                                  ║
║     REGLA FUNDAMENTAL: Ninguna capa interior conoce la existencia de las externas║
╚══════════════════════════════════════════════════════════════════════════════════╝
```

---

## 3. Estructura de Archivos y su Rol

```
hotel_mcp_server/
│
├── main.py                          ← COMPOSITION ROOT (único que conoce TODO)
│   └── _create_repository()         └── Decide Mock vs HTTP según env vars
│   └── create_mcp_server(repo)          └── Inyecta dependencias
│   └── create_app(mcp_server)               └── Levanta uvicorn
│   └── uvicorn.run()
│
├── config.py                        ← CONFIGURACIÓN ÚNICA
│   └── Settings(BaseSettings)        └── Prefijo: HOTEL_MCP_*
│       ├── host = "127.0.0.1"            └── Leer .env o variables de entorno
│       ├── port = 8000
│       ├── use_mock = True
│       ├── api_base_url
│       ├── api_key
│       └── api_timeout = 30.0
│
├── domain/                          ← NÚCLEO: Reglas de negocio puras
│   ├── entities.py
│   │   ├── Hotel (frozen dataclass)  └── id, name, address, city, stars, amenities
│   │   ├── Disponibilidad            └── hotel + fecha_entrada + precio_noche + moneda
│   │   └── Amenity (Enum, 10 vals)   └── wifi, piscina, spa, gimnasio...
│   │
│   └── repositories.py
│       ├── HotelRepository (ABC)     └── Contrato: buscar_disponibilidad() → List[Disponibilidad]
│       └── HotelRepositoryError      └── Excepción de dominio con causa encadenada
│
├── application/                     ← CASOS DE USO: Orquestación del negocio
│   ├── dtos.py
│   │   ├── BuscarHotelesRequest      └── Validación: destino, fechas, estrellas, amenities
│   │   ├── HotelDisponibleResponse   └── Salida por hotel + precio_total calculado
│   │   └── BuscarHotelesResponse     └── Wrapper: destino + total_resultados + hoteles[]
│   │
│   └── use_cases.py
│       └── SearchHotelsUseCase
│           ├── __init__(repository)  └── Recibe HotelRepository (abstracción)
│           └── execute(request)      └── Llama repo → transforma entities → retorna DTOs
│
└── infrastructure/                  ← IMPLEMENTACIONES CONCRETAS + FRAMEWORKS
    │
    ├── repositories/
    │   └── hotel_api_repository.py
    │       ├── MockHotelRepository   └── 8 hoteles hardcoded, filtrado en memoria
    │       └── HttpHotelRepository   └── httpx async → API REST externa
    │
    ├── mcp/
    │   ├── server.py
    │   │   └── create_mcp_server()   └── Factory: crea Server("hotel-availability-server")
    │   │
    │   └── tools.py
    │       ├── BUSCAR_HOTELES_SCHEMA  └── JSON Schema del tool
    │       └── register_tools()       └── @list_tools + @call_tool handlers
    │
    └── delivery/
        └── app.py
            └── create_app()          └── FastAPI con CORS + 2 transportes montados
                ├── /health            └── Health check JSON
                ├── /mcp               └── Streamable HTTP (moderno)
                ├── /sse               └── SSE stream (legado)
                └── /messages          └── JSON-RPC receiver (legado)
```

---

## 4. Flujo Completo de una Petición

```
╔══════════════════════════════════════════════════════════════════════════════════════╗
║  PETICIÓN: buscar_hoteles({destino:"Cancún", fecha_entrada:"2026-03-01", ...})       ║
╠══════════════════════════════════════════════════════════════════════════════════════╣
║                                                                                      ║
║  ┌──────────────┐                                                                    ║
║  │  AI Client   │                                                                    ║
║  │ (Claude, etc)│                                                                    ║
║  └──────┬───────┘                                                                    ║
║         │ POST /mcp   ─── JSON-RPC: {"method":"tools/call","params":{...}}           ║
║         ▼                                                                            ║
║  ┌──────────────────────────────────────────────────────────────────────────────┐    ║
║  │  CAPA 3: DELIVERY — app.py                                                   │    ║
║  │                                                                              │    ║
║  │  1. Middleware CORS verifica headers                                         │    ║
║  │  2. Middleware Error captura excepciones → JSON-RPC error format             │    ║
║  │  3. StreamableHTTPSessionManager recibe request                              │    ║
║  │  4. Parsea JSON-RPC, identifica method = "tools/call"                        │    ║
║  └──────────────────────────────┬───────────────────────────────────────────────┘    ║
║                                 │ Delega a MCP Server                                ║
║                                 ▼                                                    ║
║  ┌──────────────────────────────────────────────────────────────────────────────┐    ║
║  │  CAPA 3: MCP PROTOCOL — tools.py                                             │    ║
║  │                                                                              │    ║
║  │  5. @call_tool handler recibe tool_name="buscar_hoteles", arguments={...}   │    ║
║  │  6. Pydantic: BuscarHotelesRequest(**arguments)                              │    ║
║  │     ├─ Valida: destino (2-100 chars) ✓                                      │    ║
║  │     ├─ Valida: fecha_salida > fecha_entrada ✓                               │    ║
║  │     └─ Convierte: amenities strings → Amenity enum ✓                        │    ║
║  │  7. Si validación falla → return TextContent(error JSON) ← EARLY RETURN     │    ║
║  └──────────────────────────────┬───────────────────────────────────────────────┘    ║
║                                 │ Request válido                                     ║
║                                 ▼                                                    ║
║  ┌──────────────────────────────────────────────────────────────────────────────┐    ║
║  │  CAPA 2: USE CASE — use_cases.py                                             │    ║
║  │                                                                              │    ║
║  │  8. SearchHotelsUseCase.execute(request)                                    │    ║
║  │  9. Llama: repository.buscar_disponibilidad(                                │    ║
║  │       destino="Cancún",                                                     │    ║
║  │       fecha_entrada=date(2026,3,1),                                         │    ║
║  │       fecha_salida=date(2026,3,7),                                          │    ║
║  │       estrellas=5,                                                          │    ║
║  │       amenities=[Amenity.wifi, Amenity.piscina]                             │    ║
║  │     )                                                                       │    ║
║  └──────────────────────────────┬───────────────────────────────────────────────┘    ║
║                                 │ Delega a repositorio (sin saber cuál)              ║
║                                 ▼                                                    ║
║  ┌──────────────────────────────────────────────────────────────────────────────┐    ║
║  │  CAPA 3: REPOSITORY — hotel_api_repository.py                                │    ║
║  │                                                                              │    ║
║  │  [Si USE_MOCK=true] MockHotelRepository:                                    │    ║
║  │  10a. Recorre 8 hoteles en memoria                                          │    ║
║  │  10b. Filtra por destino (case-insensitive, parcial en ciudad/país)         │    ║
║  │  10c. Filtra por estrellas (exacto)                                         │    ║
║  │  10d. Filtra por amenities (subset check: todos los pedidos deben estar)    │    ║
║  │  10e. Genera precio random ($50-$500), disponibilidad random (1-15 rooms)  │    ║
║  │  10f. Retorna List[Disponibilidad]                                          │    ║
║  │                                                                              │    ║
║  │  [Si USE_MOCK=false] HttpHotelRepository:                                   │    ║
║  │  10a. Construye query params                                                │    ║
║  │  10b. httpx.AsyncClient.get(base_url + "/hotels", params=...)              │    ║
║  │  10c. Si 4xx/5xx → HotelRepositoryError                                    │    ║
║  │  10d. Mapea JSON response → List[Disponibilidad]                            │    ║
║  └──────────────────────────────┬───────────────────────────────────────────────┘    ║
║                                 │ List[Disponibilidad]                               ║
║                                 ▼                                                    ║
║  ┌──────────────────────────────────────────────────────────────────────────────┐    ║
║  │  CAPA 2: USE CASE (continuación)                                             │    ║
║  │                                                                              │    ║
║  │  11. Por cada Disponibilidad → HotelDisponibleResponse(                     │    ║
║  │         hotel_id, nombre, ciudad, pais, estrellas, amenities,               │    ║
║  │         fecha_entrada, fecha_salida, habitaciones_disponibles,              │    ║
║  │         precio_por_noche, precio_total = precio × (salida - entrada).days,  │    ║
║  │         moneda                                                              │    ║
║  │      )                                                                      │    ║
║  │  12. Retorna BuscarHotelesResponse(destino, total_resultados, hoteles=[])  │    ║
║  └──────────────────────────────┬───────────────────────────────────────────────┘    ║
║                                 │ DTO listo                                          ║
║                                 ▼                                                    ║
║  ┌──────────────────────────────────────────────────────────────────────────────┐    ║
║  │  CAPA 3: MCP (continuación)                                                  │    ║
║  │                                                                              │    ║
║  │  13. response.model_dump_json(indent=2) → JSON string                      │    ║
║  │  14. return [TextContent(type="text", text=json_string)]                    │    ║
║  └──────────────────────────────┬───────────────────────────────────────────────┘    ║
║                                 │ JSON-RPC response                                  ║
║                                 ▼                                                    ║
║  ┌──────────────┐                                                                    ║
║  │  AI Client   │ ← Recibe JSON con hoteles, precios, disponibilidad                 ║
║  │  (Claude)    │                                                                    ║
║  └──────────────┘                                                                    ║
╚══════════════════════════════════════════════════════════════════════════════════════╝
```

---

## 5. Diagrama de Componentes y Dependencias

```
                        ┌─────────────────────────────────────┐
                        │           main.py                   │
                        │      (Composition Root)             │
                        │                                     │
                        │  Conoce TODAS las implementaciones  │
                        │  Inyecta dependencias               │
                        │  Único punto de arranque            │
                        └──────────────┬──────────────────────┘
                                       │ crea y conecta
              ┌────────────────────────┼────────────────────────┐
              ▼                        ▼                        ▼
    ┌──────────────────┐   ┌───────────────────────┐  ┌───────────────────┐
    │   config.py      │   │   create_mcp_server() │  │   create_app()    │
    │                  │   │    (server.py)         │  │   (app.py)        │
    │  settings.*      │   │                        │  │                   │
    │  (singleton)     │   │  Server("hotel-...")   │  │  FastAPI + CORS   │
    └──────────────────┘   └───────────┬────────────┘  └─────────┬─────────┘
                                       │                          │
                           ┌───────────┘                ┌─────────┘
                           ▼                            ▼
               ┌───────────────────────┐    ┌─────────────────────────────┐
               │     tools.py          │    │         app.py              │
               │                       │    │                             │
               │  register_tools()     │    │  /mcp  ← StreamableHTTP    │
               │  @list_tools          │    │  /sse  ← SSE legacy         │
               │  @call_tool           │    │  /messages ← JSON-RPC recv  │
               │                       │    │  /health ← health check     │
               └──────────┬────────────┘    └─────────────────────────────┘
                          │ invoca
                          ▼
               ┌──────────────────────┐
               │   use_cases.py       │
               │                      │
               │  SearchHotelsUseCase │
               │  execute(request)    │
               └──────────┬───────────┘
                          │ depende de (abstracción)
                          ▼
               ┌──────────────────────┐
               │  repositories.py     │
               │                      │
               │  HotelRepository     │◄──────────────────────────────┐
               │  (ABC / interface)   │                               │
               └──────────────────────┘                               │
                                                         implementan  │
                    ┌──────────────────────────────────────────────┐  │
                    │         hotel_api_repository.py              │  │
                    │                                              │  │
                    │  MockHotelRepository ──────────────────────►─┤  │
                    │  • 8 hoteles en memoria                      │  │
                    │  • Filtrado por ciudad, estrellas, amenities │──┘
                    │  • Precios y disponibilidad random           │
                    │                                              │
                    │  HttpHotelRepository ──────────────────────►─┤
                    │  • httpx AsyncClient                         │──┘
                    │  • Autenticación Bearer                      │
                    │  • Timeout configurable                      │
                    └──────────────────────────────────────────────┘
```

---

## 6. Capa de Dominio: Modelo de Datos

```
┌────────────────────────────────────────────────────────────────────────┐
│                         ENTIDADES DE DOMINIO                           │
├────────────────────────────────────────────────────────────────────────┤
│                                                                        │
│  ┌─────────────────────────────────────────────────────────────────┐  │
│  │  Hotel (frozen dataclass — inmutable)                           │  │
│  │                                                                  │  │
│  │  id: str                                                        │  │
│  │  nombre: str                                                    │  │
│  │  direccion: str                                                 │  │
│  │  ciudad: str                                                    │  │
│  │  pais: str                                                      │  │
│  │  estrellas: int (1-5)                                          │  │
│  │  amenities: List[Amenity]                                      │  │
│  │  url_imagen: str | None                                        │  │
│  └────────────────────────────────┬────────────────────────────────┘  │
│                                   │ 1:N                                │
│                                   ▼                                    │
│  ┌─────────────────────────────────────────────────────────────────┐  │
│  │  Disponibilidad (frozen dataclass)                              │  │
│  │                                                                  │  │
│  │  hotel: Hotel ◄─────────────────────────────────────────────   │  │
│  │  fecha_entrada: date                                            │  │
│  │  fecha_salida: date                                             │  │
│  │  habitaciones_disponibles: int                                  │  │
│  │  precio_por_noche: Decimal                                     │  │
│  │  moneda: str (ej: "USD")                                       │  │
│  └─────────────────────────────────────────────────────────────────┘  │
│                                                                        │
│  ┌─────────────────────────────────────────────────────────────────┐  │
│  │  Amenity (Enum — 10 valores)                                    │  │
│  │                                                                  │  │
│  │  wifi · piscina · gimnasio · estacionamiento · restaurante      │  │
│  │  spa · bar · aire_acondicionado · desayuno_incluido · pet_friendly│ │
│  └─────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 7. Capa de Transporte: SSE vs Streamable HTTP

```
╔══════════════════════════════════════════════════════════════════════════╗
║                    DOS TRANSPORTES MONTADOS EN PARALELO                  ║
╠═══════════════════════════════╦══════════════════════════════════════════╣
║    STREAMABLE HTTP (moderno)  ║    SSE LEGACY (compatibilidad)           ║
╠═══════════════════════════════╬══════════════════════════════════════════╣
║                               ║                                          ║
║  Endpoint único: /mcp         ║  Endpoints separados:                    ║
║                               ║    GET  /sse       (stream)              ║
║  POST /mcp  → enviar mensaje  ║    POST /messages  (recibir)             ║
║  GET  /mcp  → abrir stream    ║                                          ║
║  DELETE /mcp → cerrar sesión  ║  Flujo SSE:                              ║
║                               ║  1. Cliente GET /sse → abre stream      ║
║  Gestión de sesiones:         ║  2. Server envía URL de messages         ║
║  StreamableHTTPSessionManager ║  3. Cliente POST /messages con JSON-RPC  ║
║                               ║  4. Respuesta vía stream SSE             ║
║  Uso: MCP Inspector moderno,  ║                                          ║
║  Claude Desktop reciente      ║  Uso: Claude Desktop < 0.7,             ║
║                               ║  clientes MCP legacy                     ║
╚═══════════════════════════════╩══════════════════════════════════════════╝

  Header expuesto: mcp-session-id (permite CORS)
  CORS: allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
```

---

## 8. Manejo de Errores: 3 Niveles

```
tools.py → call_tool handler
│
├── NIVEL 1: ValidationError (Pydantic)
│   │ BuscarHotelesRequest(**arguments) falla
│   └── return TextContent({
│           "error": "Parámetros inválidos",
│           "detalle": str(validation_error)
│         })
│
├── NIVEL 2: HotelRepositoryError (Dominio)
│   │ repository.buscar_disponibilidad() lanza
│   └── return TextContent({
│           "error": "Error consultando disponibilidad",
│           "detalle": str(repo_error)
│         })
│
└── NIVEL 3: Exception (Genérico)
    │ Cualquier excepción no esperada
    └── return TextContent({
            "error": "Error interno del servidor",
            "detalle": str(exception)
          })

app.py → Middleware de error global
└── Captura excepciones HTTP no manejadas
    └── Response JSON-RPC {"error": {"code": -32000, "message": "..."}}
```

---

## 9. Inyección de Dependencias: Composition Root

```
main.py — El único archivo que "sabe todo"

┌──────────────────────────────────────────────────────────────────────┐
│  def main():                                                         │
│                                                                      │
│    # PASO 1: Crear repositorio según configuración                   │
│    if settings.use_mock:                                             │
│        repository = MockHotelRepository()    ← Implementación A     │
│    else:                                                             │
│        repository = HttpHotelRepository(     ← Implementación B     │
│            base_url=settings.api_base_url,                          │
│            api_key=settings.api_key,                                │
│            timeout=settings.api_timeout                             │
│        )                                                             │
│                                                                      │
│    # PASO 2: Crear servidor MCP inyectando repositorio               │
│    mcp_server = create_mcp_server(repository)                        │
│    #           └── SearchHotelsUseCase(repository)                   │
│    #               └── HotelRepository (abstracción)                 │
│                                                                      │
│    # PASO 3: Crear app HTTP inyectando servidor MCP                  │
│    app = create_app(mcp_server)                                      │
│    #       └── StreamableHTTPSessionManager(mcp_server.handle)       │
│    #       └── SseServerTransport → mcp_server.run()                 │
│                                                                      │
│    # PASO 4: Arrancar servidor ASGI                                   │
│    uvicorn.run(app, host=settings.host, port=settings.port)          │
└──────────────────────────────────────────────────────────────────────┘

RESULTADO: SearchHotelsUseCase NUNCA sabe si hay Mock o HTTP.
           Solo sabe que tiene un HotelRepository.
```

---

## 10. Stack Tecnológico Completo

```
┌──────────────────────────────────────────────────────────────────────┐
│                      STACK TECNOLÓGICO                               │
├────────────────────┬─────────────────────────────────────────────────┤
│  CAPA              │  TECNOLOGÍAS                                    │
├────────────────────┼─────────────────────────────────────────────────┤
│  Runtime           │  Python 3.11+ · asyncio · Windows 11           │
├────────────────────┼─────────────────────────────────────────────────┤
│  HTTP Server       │  uvicorn (ASGI) + FastAPI + Starlette           │
├────────────────────┼─────────────────────────────────────────────────┤
│  MCP Protocol      │  mcp SDK 1.26+ (Anthropic)                     │
│                    │  · Server · Tool · TextContent                   │
│                    │  · SseServerTransport                           │
│                    │  · StreamableHTTPSessionManager                 │
├────────────────────┼─────────────────────────────────────────────────┤
│  HTTP Client       │  httpx 0.27+ (async)                            │
├────────────────────┼─────────────────────────────────────────────────┤
│  Validación/Schema │  Pydantic v2 (modelos, DTOs, validación)        │
│  Configuración     │  pydantic-settings (env vars con prefijo)       │
├────────────────────┼─────────────────────────────────────────────────┤
│  SSE               │  sse-starlette 2.1+                             │
├────────────────────┼─────────────────────────────────────────────────┤
│  Protocolo         │  JSON-RPC 2.0 sobre HTTP                        │
├────────────────────┼─────────────────────────────────────────────────┤
│  Patrón            │  Clean Architecture + SOLID + DI (sin framework)│
└────────────────────┴─────────────────────────────────────────────────┘
```

---

## 11. Variables de Entorno y Configuración

```
┌──────────────────────────────────────────────────────────────────────┐
│  Prefijo: HOTEL_MCP_                                                 │
├───────────────────────────┬──────────────────┬───────────────────────┤
│  Variable                 │  Default          │  Descripción          │
├───────────────────────────┼──────────────────┼───────────────────────┤
│  HOTEL_MCP_HOST           │  127.0.0.1        │  Dirección bind       │
│  HOTEL_MCP_PORT           │  8000             │  Puerto HTTP          │
│  HOTEL_MCP_LOG_LEVEL      │  INFO             │  Nivel de logs        │
│  HOTEL_MCP_USE_MOCK       │  true             │  Mock vs API real     │
│  HOTEL_MCP_API_BASE_URL   │  https://...      │  URL API externa      │
│  HOTEL_MCP_API_KEY        │  (vacío)          │  Bearer token         │
│  HOTEL_MCP_API_TIMEOUT    │  30.0             │  Timeout HTTP (seg)   │
└───────────────────────────┴──────────────────┴───────────────────────┘

Ejemplo para conectar API real:
  set HOTEL_MCP_USE_MOCK=false
  set HOTEL_MCP_API_BASE_URL=https://mi-api.com/v1
  set HOTEL_MCP_API_KEY=sk-mi-clave-secreta
```

---

## 12. Herramienta MCP Expuesta: buscar_hoteles

```
Tool: buscar_hoteles
Descripción: Busca hoteles disponibles por destino, fechas y filtros opcionales

┌──────────────────────────────────────────────────────────────────────┐
│  INPUT (JSON Schema)                                                 │
├────────────────────┬───────────────┬──────────────────────────────────┤
│  Campo             │  Tipo         │  Reglas                          │
├────────────────────┼───────────────┼──────────────────────────────────┤
│  destino           │  string*      │  2-100 chars, requerido          │
│  fecha_entrada     │  string*      │  YYYY-MM-DD, requerido           │
│  fecha_salida      │  string*      │  YYYY-MM-DD > entrada, requerido │
│  estrellas         │  integer      │  1-5, opcional                   │
│  amenities         │  string[]     │  Lista de Amenity enum, opcional │
└────────────────────┴───────────────┴──────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│  OUTPUT (BuscarHotelesResponse JSON)                                 │
├──────────────────────────────────────────────────────────────────────┤
│  {                                                                   │
│    "destino": "Cancún",                                              │
│    "total_resultados": 2,                                            │
│    "hoteles": [                                                      │
│      {                                                               │
│        "hotel_id": "hotel_001",                                      │
│        "nombre": "Hotel Sol Caribe",                                 │
│        "ciudad": "Cancún",                                           │
│        "pais": "México",                                             │
│        "estrellas": 5,                                               │
│        "amenities": ["wifi", "piscina", "spa"],                     │
│        "fecha_entrada": "2026-03-01",                                │
│        "fecha_salida": "2026-03-07",                                 │
│        "habitaciones_disponibles": 8,                                │
│        "precio_por_noche": 350.00,                                   │
│        "precio_total": 2100.00,          ← calculado: × 6 noches    │
│        "moneda": "USD"                                               │
│      }                                                               │
│    ]                                                                 │
│  }                                                                   │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 13. Puntos de Extensibilidad

```
¿QUIERO AGREGAR...?           ¿QUÉ MODIFICO?            ¿QUÉ NO TOCO?
─────────────────────────────────────────────────────────────────────────
Nueva fuente de datos         infrastructure/repositories/  domain/
(Redis, GraphQL, BD)          main.py (_create_repository)  application/

Nueva herramienta MCP         application/ (nuevo use case)  domain/
(buscar_vuelos, etc.)         infrastructure/mcp/tools.py    repositories/

Nuevo transporte              infrastructure/delivery/app.py  todo lo demás
(WebSocket, gRPC, stdio)

Nueva validación de negocio   domain/entities.py              infrastructure/
                              application/dtos.py

Nueva config de entorno       config.py                       todo lo demás
```

---

## 14. SOLID en este Proyecto

```
┌──────┬──────────────────────────────────────────────────────────────────┐
│  S   │  Single Responsibility                                           │
│      │  entities.py → solo modelos                                      │
│      │  use_cases.py → solo orquestación                               │
│      │  tools.py → solo mapeo MCP ↔ use cases                          │
│      │  app.py → solo transporte HTTP                                   │
│      │  repositories/ → solo acceso a datos                            │
├──────┼──────────────────────────────────────────────────────────────────┤
│  O   │  Open/Closed                                                     │
│      │  Agregar MockRedisRepository sin tocar SearchHotelsUseCase      │
│      │  Agregar buscar_vuelos sin tocar buscar_hoteles                  │
├──────┼──────────────────────────────────────────────────────────────────┤
│  L   │  Liskov Substitution                                             │
│      │  MockHotelRepository y HttpHotelRepository son intercambiables  │
│      │  SearchHotelsUseCase funciona igual con cualquiera               │
├──────┼──────────────────────────────────────────────────────────────────┤
│  I   │  Interface Segregation                                           │
│      │  HotelRepository solo tiene 1 método: buscar_disponibilidad     │
│      │  Ninguna implementación forzada a implementar métodos innecesarios│
├──────┼──────────────────────────────────────────────────────────────────┤
│  D   │  Dependency Inversion                                            │
│      │  SearchHotelsUseCase → HotelRepository (ABC, abstracción)       │
│      │  Nunca → MockHotelRepository o HttpHotelRepository (concreto)   │
└──────┴──────────────────────────────────────────────────────────────────┘
```

---

*Generado: Febrero 2026 · Hotel Availability MCP Server v1.0.0*
