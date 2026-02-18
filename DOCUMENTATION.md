# Documentación Técnica Completa

## Hotel Availability MCP Server

**Versión:** 1.0.0
**Fecha:** Febrero 2026
**Plataforma:** Windows 11 · Python 3.11+

---

## Tabla de Contenidos

1. [¿Qué es este proyecto?](#1-qué-es-este-proyecto)
2. [¿Qué es MCP (Model Context Protocol)?](#2-qué-es-mcp-model-context-protocol)
3. [Arquitectura del sistema](#3-arquitectura-del-sistema)
4. [Estructura de archivos](#4-estructura-de-archivos)
5. [Flujo completo de una petición](#5-flujo-completo-de-una-petición)
6. [Capas de Clean Architecture](#6-capas-de-clean-architecture)
7. [Principios SOLID aplicados](#7-principios-solid-aplicados)
8. [Herramientas MCP expuestas](#8-herramientas-mcp-expuestas)
9. [Stack tecnológico y dependencias](#9-stack-tecnológico-y-dependencias)
10. [Transportes: Streamable HTTP y SSE](#10-transportes-streamable-http-y-sse)
11. [Sistema de configuración](#11-sistema-de-configuración)
12. [Manejo de errores](#12-manejo-de-errores)
13. [Instalación y ejecución](#13-instalación-y-ejecución)
14. [Pruebas con MCP Inspector](#14-pruebas-con-mcp-inspector)
15. [Integración con clientes MCP](#15-integración-con-clientes-mcp)
16. [Catálogo de datos mock](#16-catálogo-de-datos-mock)
17. [Extensibilidad](#17-extensibilidad)
18. [Glosario](#18-glosario)

---

## 1. ¿Qué es este proyecto?

Este es un **servidor MCP** (Model Context Protocol) que permite a modelos de IA (como Claude, GPT, etc.) buscar disponibilidad de hoteles en tiempo real a través de una herramienta estructurada.

Cuando un modelo de IA se conecta a este servidor, obtiene acceso a la herramienta `buscar_hoteles`, que le permite consultar hoteles disponibles indicando un destino, fechas y filtros opcionales. El servidor procesa la petición, consulta un repositorio de datos (mock o API real) y devuelve resultados estructurados en JSON.

**Caso de uso práctico:** Un usuario le dice a un asistente IA _"Busca hoteles de 5 estrellas en Cancún para la primera semana de marzo"_. El modelo de IA invoca la herramienta `buscar_hoteles` de este servidor y obtiene una lista de hoteles con precios, disponibilidad y detalles.

---

## 2. ¿Qué es MCP (Model Context Protocol)?

MCP es un protocolo abierto creado por Anthropic que estandariza la comunicación entre modelos de IA y fuentes de datos o herramientas externas. Funciona como un puente universal:

```
┌────────────┐         MCP (JSON-RPC)        ┌────────────────┐
│  Modelo IA │ ◄──────────────────────────── │  Servidor MCP  │
│  (Cliente) │ ────────────────────────────► │  (Este proyecto)│
└────────────┘                                └────────────────┘
```

### Conceptos clave de MCP

| Concepto | Descripción |
|----------|-------------|
| **Server** | Programa que expone capacidades (herramientas, recursos, prompts) a los clientes. Es lo que implementa este proyecto. |
| **Client** | Aplicación que se conecta al servidor (ej: Claude Desktop, VS Code con Copilot, MCP Inspector). |
| **Tool** | Función ejecutable que el modelo puede invocar. En nuestro caso: `buscar_hoteles`. |
| **Transport** | Mecanismo de comunicación. Soportamos **Streamable HTTP** (moderno) y **SSE** (legacy). |
| **JSON-RPC** | Protocolo de mensajería subyacente. Cada petición y respuesta viaja como un mensaje JSON-RPC 2.0. |

### Ciclo de vida de una sesión MCP

```
1. INITIALIZE     →  Cliente envía capabilities, servidor responde con las suyas
2. LIST TOOLS     →  Cliente solicita la lista de herramientas disponibles
3. CALL TOOL      →  Cliente invoca una herramienta con argumentos
4. RESPONSE       →  Servidor devuelve el resultado como TextContent
5. (repetir 3-4)  →  Se pueden hacer múltiples llamadas en la misma sesión
```

---

## 3. Arquitectura del sistema

El proyecto sigue **Clean Architecture** (arquitectura limpia), donde las dependencias apuntan siempre hacia el centro:

```
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║   ┌──────────────────────────────────────────────────────────┐   ║
║   │              INFRASTRUCTURE (Capa externa)               │   ║
║   │                                                          │   ║
║   │  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐   │   ║
║   │  │  Delivery    │  │   MCP        │  │  Repositories │   │   ║
║   │  │  (FastAPI    │  │   (Tools,    │  │  (Mock, HTTP) │   │   ║
║   │  │   + SSE)     │  │    Server)   │  │               │   │   ║
║   │  └──────┬───────┘  └──────┬───────┘  └───────┬───────┘   │   ║
║   │         │                 │                   │           │   ║
║   │   ┌─────┴─────────────────┴───────────────────┴─────┐    │   ║
║   │   │           APPLICATION (Casos de uso)            │    │   ║
║   │   │                                                 │    │   ║
║   │   │  ┌───────────────────┐  ┌────────────────────┐  │    │   ║
║   │   │  │ SearchHotelsUseCase│  │ DTOs (Request/Resp)│  │    │   ║
║   │   │  └─────────┬─────────┘  └────────────────────┘  │    │   ║
║   │   │            │                                    │    │   ║
║   │   │   ┌────────┴──────────────────────────────┐     │    │   ║
║   │   │   │         DOMAIN (Núcleo)               │     │    │   ║
║   │   │   │                                       │     │    │   ║
║   │   │   │  Hotel  ·  Disponibilidad  ·  Amenity │     │    │   ║
║   │   │   │  HotelRepository (interfaz)           │     │    │   ║
║   │   │   └───────────────────────────────────────┘     │    │   ║
║   │   └─────────────────────────────────────────────────┘    │   ║
║   └──────────────────────────────────────────────────────────┘   ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
```

**Regla de dependencia:** Las capas internas NUNCA conocen a las externas. El dominio no sabe que existe FastAPI, MCP o httpx.

---

## 4. Estructura de archivos

```
hotel_mcp_server/
│
├── __init__.py                                # Paquete raíz
├── config.py                                  # Configuración (pydantic-settings)
├── main.py                                    # Punto de entrada (Composition Root)
│
├── domain/                                    # 🔵 CAPA DE DOMINIO
│   ├── __init__.py
│   ├── entities.py                            #    Hotel, Disponibilidad, Amenity
│   └── repositories.py                        #    HotelRepository (ABC), HotelRepositoryError
│
├── application/                               # 🟢 CAPA DE APLICACIÓN
│   ├── __init__.py
│   ├── dtos.py                                #    BuscarHotelesRequest, BuscarHotelesResponse
│   └── use_cases.py                           #    SearchHotelsUseCase
│
└── infrastructure/                            # 🟠 CAPA DE INFRAESTRUCTURA
    ├── __init__.py
    ├── repositories/
    │   ├── __init__.py
    │   └── hotel_api_repository.py            #    MockHotelRepository, HttpHotelRepository
    ├── mcp/
    │   ├── __init__.py
    │   ├── tools.py                           #    Registro de herramienta "buscar_hoteles"
    │   └── server.py                          #    Fábrica create_mcp_server()
    └── delivery/
        ├── __init__.py
        └── app.py                             #    FastAPI + Streamable HTTP + SSE
```

### Responsabilidad de cada archivo

| Archivo | Responsabilidad |
|---------|----------------|
| `main.py` | **Composition Root**: ensambla todas las capas, crea dependencias y lanza uvicorn. Es el único archivo que conoce TODAS las implementaciones concretas. |
| `config.py` | Carga configuración desde variables de entorno con prefijo `HOTEL_MCP_` usando `pydantic-settings`. |
| `domain/entities.py` | Define las entidades de negocio: `Hotel`, `Disponibilidad` y el enum `Amenity`. Son modelos Pydantic v2 inmutables (frozen). |
| `domain/repositories.py` | Define la interfaz abstracta `HotelRepository` (puerto de salida) y la excepción `HotelRepositoryError`. |
| `application/dtos.py` | DTOs de entrada (`BuscarHotelesRequest`) y salida (`BuscarHotelesResponse`) con validación Pydantic v2. |
| `application/use_cases.py` | `SearchHotelsUseCase`: orquesta la búsqueda. Recibe el repositorio por inyección, consulta y transforma resultados. |
| `infrastructure/repositories/hotel_api_repository.py` | Dos implementaciones del puerto: `MockHotelRepository` (datos demo) y `HttpHotelRepository` (API externa con httpx). |
| `infrastructure/mcp/tools.py` | Registra la herramienta MCP `buscar_hoteles`. Mapea JSON-RPC ↔ caso de uso. Maneja errores y devuelve `TextContent`. |
| `infrastructure/mcp/server.py` | Fábrica `create_mcp_server()`: instancia `Server`, inyecta el `SearchHotelsUseCase` y registra las tools. |
| `infrastructure/delivery/app.py` | Construye la app FastAPI, configura CORS, middleware de errores, y monta ambos transportes (Streamable HTTP en `/mcp` y SSE en `/sse`). |

---

## 5. Flujo completo de una petición

A continuación, el recorrido paso a paso de una petición desde que un modelo de IA solicita buscar hoteles hasta que recibe la respuesta:

```
 IA (Claude, GPT, etc.)
  │
  │  1. Conecta al servidor
  │     POST http://127.0.0.1:8000/mcp
  │     Body: {"jsonrpc":"2.0","method":"initialize","id":1,...}
  │
  ▼
 FastAPI (app.py)
  │
  │  2. CORS middleware verifica headers
  │  3. Error middleware envuelve la petición
  │  4. Endpoint /mcp delega a StreamableHTTPSessionManager
  │
  ▼
 StreamableHTTPSessionManager
  │
  │  5. Crea una sesión con ID único
  │  6. Crea StreamableHTTPServerTransport
  │  7. Inicia mcp_server.run() dentro de la sesión
  │
  ▼
 MCP Server (server.py)
  │
  │  8. Responde al initialize con sus capabilities
  │  9. El cliente pide tools/list → devuelve ["buscar_hoteles"]
  │ 10. El cliente envía tools/call con argumentos
  │
  ▼
 tools.py → call_tool("buscar_hoteles", arguments)
  │
  │ 11. Construye BuscarHotelesRequest validando con Pydantic
  │     - ¿destino tiene min 2 chars? ✓
  │     - ¿fecha_salida > fecha_entrada? ✓
  │     - ¿estrellas entre 1-5? ✓
  │
  ▼
 SearchHotelsUseCase.execute(request)
  │
  │ 12. Llama a self._repository.buscar_disponibilidad(...)
  │     (No sabe qué implementación es; solo conoce la interfaz)
  │
  ▼
 MockHotelRepository / HttpHotelRepository
  │
  │ 13a. MockRepo: filtra hoteles del catálogo estático por:
  │      - Destino (coincidencia parcial, case-insensitive)
  │      - Estrellas (si se especificó)
  │      - Amenities (subset check)
  │      Genera precio y disponibilidad aleatorios.
  │
  │ 13b. HttpRepo: construye query params, envía GET a la API
  │      externa con httpx, parsea la respuesta JSON.
  │
  ▼
 List[Disponibilidad]  →  de vuelta al UseCase
  │
  │ 14. Transforma entidades de dominio a DTOs de respuesta
  │     (HotelDisponibleResponse) y calcula precio_total
  │
  ▼
 BuscarHotelesResponse  →  de vuelta a tools.py
  │
  │ 15. Serializa con model_dump_json(indent=2)
  │     Envuelve en TextContent(type="text", text=json_string)
  │
  ▼
 MCP Server  →  Empaqueta en JSON-RPC response
  │
  │ 16. {"jsonrpc":"2.0","result":{"content":[...]},"id":3}
  │
  ▼
 StreamableHTTPSessionManager  →  HTTP response al cliente
  │
  │ 17. Status 200, body con el JSON-RPC
  │
  ▼
 IA recibe los hoteles y los presenta al usuario
```

---

## 6. Capas de Clean Architecture

### 6.1 Domain (Dominio)

Es el **corazón** del sistema. No tiene NINGUNA dependencia externa. Define:

**Entidades:**

| Entidad | Campos | Descripción |
|---------|--------|-------------|
| `Hotel` | `id`, `nombre`, `direccion`, `ciudad`, `pais`, `estrellas` (1-5), `amenities`, `imagen_url` | Representa un hotel. Modelo frozen (inmutable). |
| `Disponibilidad` | `hotel`, `fecha_entrada`, `fecha_salida`, `habitaciones_disponibles`, `precio_por_noche`, `moneda` | Disponibilidad de un hotel en un rango de fechas. |
| `Amenity` (enum) | `wifi`, `piscina`, `gimnasio`, `estacionamiento`, `restaurante`, `spa`, `bar`, `aire_acondicionado`, `desayuno_incluido`, `pet_friendly` | Amenidades posibles. |

**Interfaces (Puertos):**

| Interfaz | Método | Firma |
|----------|--------|-------|
| `HotelRepository` (ABC) | `buscar_disponibilidad()` | `async (destino, fecha_entrada, fecha_salida, estrellas?, amenities?) → List[Disponibilidad]` |

**Excepciones:**

| Excepción | Uso |
|-----------|-----|
| `HotelRepositoryError` | Error al consultar la fuente de datos. Encapsula la causa original. |

### 6.2 Application (Aplicación)

Orquesta la lógica de negocio. Solo depende del dominio.

**DTOs (Data Transfer Objects):**

| DTO | Tipo | Campos |
|-----|------|--------|
| `BuscarHotelesRequest` | Entrada | `destino` (str, 2-100 chars), `fecha_entrada` (date), `fecha_salida` (date), `estrellas?` (1-5), `amenities?` (list) |
| `BuscarHotelesResponse` | Salida | `destino`, `total_resultados`, `hoteles[]` |
| `HotelDisponibleResponse` | Salida (item) | `hotel_id`, `nombre`, `ciudad`, `pais`, `estrellas`, `amenities`, `fecha_entrada`, `fecha_salida`, `habitaciones_disponibles`, `precio_por_noche`, `moneda`, `precio_total` |

**Validaciones del Request DTO:**
- `destino`: mínimo 2 caracteres, máximo 100
- `estrellas`: entre 1 y 5 (si se proporciona)
- `fecha_salida` debe ser posterior a `fecha_entrada` (validador `@model_validator`)

**Caso de uso:**

| Caso de uso | Método | Qué hace |
|-------------|--------|----------|
| `SearchHotelsUseCase` | `execute(request)` | Recibe un `BuscarHotelesRequest`, invoca `repository.buscar_disponibilidad()`, calcula el `precio_total` (precio × noches) y devuelve un `BuscarHotelesResponse`. |

### 6.3 Infrastructure (Infraestructura)

Implementaciones concretas, adaptadores y capa de entrega.

**Repositorios (implementan `HotelRepository`):**

| Implementación | Fuente de datos | Cuándo se usa |
|---------------|-----------------|---------------|
| `MockHotelRepository` | Catálogo estático de 8 hoteles en memoria | Cuando `HOTEL_MCP_USE_MOCK=true` (por defecto) |
| `HttpHotelRepository` | API REST externa vía `httpx` | Cuando `HOTEL_MCP_USE_MOCK=false` |

**Adaptadores MCP:**

| Componente | Qué hace |
|-----------|----------|
| `tools.py` | Registra `buscar_hoteles` como Tool MCP con su JSON Schema. Valida entrada, ejecuta el UseCase, captura errores y serializa respuesta. |
| `server.py` | Fábrica que crea el `Server` MCP, construye el `SearchHotelsUseCase` con el repositorio inyectado y registra las tools. |

**Capa de entrega:**

| Componente | Qué hace |
|-----------|----------|
| `app.py` | Construye la app FastAPI. Configura CORS, middleware de errores JSON-RPC, y monta dos transportes: Streamable HTTP (`/mcp`) y SSE legacy (`/sse` + `/messages`). |

---

## 7. Principios SOLID aplicados

### S – Single Responsibility Principle (Responsabilidad Única)

Cada módulo tiene una sola razón para cambiar:

| Módulo | Responsabilidad única |
|--------|----------------------|
| `entities.py` | Definir la estructura de datos del dominio |
| `repositories.py` | Definir el contrato de acceso a datos |
| `use_cases.py` | Orquestar la lógica de búsqueda |
| `dtos.py` | Validar y estructurar datos de entrada/salida |
| `tools.py` | Mapear JSON-RPC ↔ casos de uso |
| `app.py` | Gestionar el transporte HTTP |
| `hotel_api_repository.py` | Implementar el acceso a datos |

### O – Open/Closed Principle (Abierto/Cerrado)

Se pueden añadir nuevas fuentes de datos sin modificar el caso de uso:

```python
# Nuevo repositorio (ejemplo futuro)
class RedisHotelRepository(HotelRepository):
    async def buscar_disponibilidad(self, ...):
        # Consulta Redis
        ...

# Solo cambias main.py (Composition Root):
repository = RedisHotelRepository(redis_url="...")
```

### L – Liskov Substitution Principle (Sustitución de Liskov)

`MockHotelRepository` y `HttpHotelRepository` son intercambiables.
Ambos implementan `HotelRepository` y devuelven `List[Disponibilidad]`.
El `SearchHotelsUseCase` funciona igual con cualquiera de ellos.

### I – Interface Segregation Principle (Segregación de Interfaces)

`HotelRepository` tiene un solo método (`buscar_disponibilidad`).
Es una interfaz pequeña y cohesiva. Los implementadores no se ven forzados a implementar métodos que no necesitan.

### D – Dependency Inversion Principle (Inversión de Dependencias)

```
SearchHotelsUseCase  ──depends on──►  HotelRepository (abstracción)
                                            ▲
                                            │ implements
                                  ┌─────────┴──────────┐
                                  │                    │
                          MockHotelRepo         HttpHotelRepo
```

El caso de uso **nunca** importa ni conoce `MockHotelRepository` o `HttpHotelRepository`.
Solo conoce la interfaz `HotelRepository`. La conexión concreta ocurre en `main.py` (Composition Root).

---

## 8. Herramientas MCP expuestas

### `buscar_hoteles`

**Descripción:** Busca hoteles disponibles en un destino para las fechas indicadas. Permite filtrar por categoría de estrellas y amenidades. Devuelve una lista de hoteles con precios, disponibilidad y detalles.

**Input Schema (JSON Schema):**

```json
{
  "type": "object",
  "properties": {
    "destino": {
      "type": "string",
      "description": "Ciudad o región de destino (ej: 'Cancún', 'Madrid')",
      "minLength": 2,
      "maxLength": 100
    },
    "fecha_entrada": {
      "type": "string",
      "format": "date",
      "description": "Fecha de check-in en formato YYYY-MM-DD"
    },
    "fecha_salida": {
      "type": "string",
      "format": "date",
      "description": "Fecha de check-out en formato YYYY-MM-DD"
    },
    "estrellas": {
      "type": "integer",
      "minimum": 1,
      "maximum": 5,
      "description": "Filtrar por categoría de estrellas (1-5). Opcional."
    },
    "amenities": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": [
          "wifi", "piscina", "gimnasio", "estacionamiento",
          "restaurante", "spa", "bar", "aire_acondicionado",
          "desayuno_incluido", "pet_friendly"
        ]
      },
      "description": "Lista de amenidades deseadas. Opcional."
    }
  },
  "required": ["destino", "fecha_entrada", "fecha_salida"]
}
```

**Parámetros:**

| Campo | Tipo | Requerido | Restricciones | Ejemplo |
|-------|------|-----------|---------------|---------|
| `destino` | string | ✅ | 2-100 caracteres | `"Cancún"` |
| `fecha_entrada` | string (date) | ✅ | Formato YYYY-MM-DD | `"2026-03-01"` |
| `fecha_salida` | string (date) | ✅ | Posterior a fecha_entrada | `"2026-03-05"` |
| `estrellas` | integer | ❌ | 1-5 | `5` |
| `amenities` | string[] | ❌ | Valores del enum | `["wifi", "piscina"]` |

**Ejemplo de invocación (JSON-RPC):**

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "buscar_hoteles",
    "arguments": {
      "destino": "Cancún",
      "fecha_entrada": "2026-03-01",
      "fecha_salida": "2026-03-05",
      "estrellas": 5
    }
  }
}
```

**Ejemplo de respuesta exitosa:**

```json
{
  "destino": "Cancún",
  "total_resultados": 1,
  "hoteles": [
    {
      "hotel_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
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

**Ejemplo de respuesta con error de validación:**

```json
{
  "error": "Parámetros de entrada inválidos",
  "detalle": "Value error, La fecha de salida debe ser posterior a la de entrada"
}
```

**Ejemplo de respuesta con error de repositorio:**

```json
{
  "error": "Error al consultar disponibilidad de hoteles",
  "detalle": "API respondió con status 503"
}
```

---

## 9. Stack tecnológico y dependencias

| Dependencia | Versión | Rol en el proyecto |
|------------|---------|-------------------|
| **Python** | 3.11+ | Lenguaje base. Usa `async/await` para programación asíncrona. |
| **FastAPI** | ≥ 0.115 | Framework web asíncrono. Maneja los endpoints HTTP, CORS y middleware. |
| **uvicorn** | ≥ 0.32 | Servidor ASGI que ejecuta la aplicación FastAPI. Compatible con Windows. |
| **mcp** | ≥ 1.1 (instalada: 1.26) | SDK oficial del Model Context Protocol. Provee `Server`, `SseServerTransport`, `StreamableHTTPSessionManager`, tipos `Tool`, `TextContent`, etc. |
| **httpx** | ≥ 0.27 | Cliente HTTP asíncrono. Usado por `HttpHotelRepository` para consultar APIs externas. |
| **Pydantic** | ≥ 2.9 (v2) | Validación de datos, serialización JSON y definición de esquemas. Usado en entidades, DTOs y configuración. |
| **pydantic-settings** | ≥ 2.6 | Carga de configuración desde variables de entorno y archivos `.env`. |
| **sse-starlette** | ≥ 2.1 | Soporte para Server-Sent Events en Starlette/FastAPI. Dependencia del transporte SSE. |
| **starlette** | ≥ 0.41 | Framework ASGI subyacente a FastAPI. Manejo de requests/responses de bajo nivel. |

### ¿Por qué se eligió cada tecnología?

- **FastAPI** en vez de Flask: soporte nativo de `async/await`, validación automática con Pydantic, documentación OpenAPI.
- **httpx** en vez de `requests`: cliente HTTP asíncrono, API compatible, soporte de HTTP/2.
- **Pydantic v2** en vez de v1: rendimiento 5-50x mejor (core en Rust), `model_validator`, `model_config`.
- **mcp SDK**: librería oficial que abstrae JSON-RPC, gestión de sesiones, serialización de herramientas.

---

## 10. Transportes: Streamable HTTP y SSE

El servidor soporta **dos transportes** simultáneamente para máxima compatibilidad:

### 10.1 Streamable HTTP (Moderno — Recomendado)

| Aspecto | Detalle |
|---------|---------|
| **Endpoint** | `/mcp` |
| **Métodos HTTP** | `GET`, `POST`, `DELETE` |
| **Gestión de sesiones** | Automática vía `StreamableHTTPSessionManager` |
| **Header de sesión** | `mcp-session-id` |
| **Compatibilidad** | MCP Inspector, SDKs modernos |

**Cómo funciona:**

```
POST /mcp   →  Enviar mensajes JSON-RPC (initialize, tools/call, etc.)
GET  /mcp   →  Abrir stream SSE para notificaciones server→client
DELETE /mcp →  Terminar la sesión activa
```

El `StreamableHTTPSessionManager` gestiona automáticamente:
- Creación de sesiones cuando llega un `POST` sin `mcp-session-id`
- Reutilización de sesiones cuando el header está presente
- Cleanup al recibir `DELETE`

### 10.2 SSE Legacy (Compatibilidad)

| Aspecto | Detalle |
|---------|---------|
| **Endpoints** | `GET /sse` + `POST /messages` |
| **Gestión de sesiones** | Manual vía query parameter `session_id` |
| **Compatibilidad** | Clientes MCP antiguos |

**Cómo funciona:**

```
GET /sse         →  Establece conexión SSE; recibe la URL de /messages
POST /messages   →  Envía mensajes JSON-RPC con session_id en query string
```

### 10.3 Endpoints adicionales

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/health` | GET | Health check. Devuelve `{"status": "healthy", ...}` |

---

## 11. Sistema de configuración

La configuración usa `pydantic-settings` y carga valores desde **variables de entorno** con prefijo `HOTEL_MCP_` o desde un archivo `.env`.

| Variable de entorno | Tipo | Default | Descripción |
|---------------------|------|---------|-------------|
| `HOTEL_MCP_HOST` | str | `127.0.0.1` | Dirección IP de escucha |
| `HOTEL_MCP_PORT` | int | `8000` | Puerto de escucha |
| `HOTEL_MCP_LOG_LEVEL` | str | `INFO` | Nivel de logging (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `HOTEL_MCP_USE_MOCK` | bool | `true` | `true` = datos de demostración, `false` = API externa |
| `HOTEL_MCP_API_BASE_URL` | str | `https://api.example.com` | URL base de la API de hoteles (solo si `USE_MOCK=false`) |
| `HOTEL_MCP_API_KEY` | str | *(vacío)* | API key para autenticación Bearer (solo si `USE_MOCK=false`) |
| `HOTEL_MCP_API_TIMEOUT` | float | `30.0` | Timeout en segundos para peticiones HTTP |

**Ejemplo de archivo `.env`:**

```env
HOTEL_MCP_HOST=0.0.0.0
HOTEL_MCP_PORT=9000
HOTEL_MCP_LOG_LEVEL=DEBUG
HOTEL_MCP_USE_MOCK=false
HOTEL_MCP_API_BASE_URL=https://api.booking-service.com
HOTEL_MCP_API_KEY=sk-abc123xyz
HOTEL_MCP_API_TIMEOUT=15.0
```

---

## 12. Manejo de errores

El sistema tiene **tres niveles** de captura de errores:

### Nivel 1: Validación de entrada (tools.py)

Cuando Pydantic rechaza los argumentos (campo faltante, tipo incorrecto, fecha inválida):

```json
{
  "error": "Parámetros de entrada inválidos",
  "detalle": "1 validation error for BuscarHotelesRequest\ndestino\n  String should have at least 2 characters"
}
```

### Nivel 2: Error del repositorio (tools.py)

Cuando la fuente de datos falla (API caída, timeout, etc.):

```json
{
  "error": "Error al consultar disponibilidad de hoteles",
  "detalle": "API respondió con status 503"
}
```

### Nivel 3: Middleware global (app.py)

Cualquier excepción no capturada por los niveles anteriores:

```json
{
  "jsonrpc": "2.0",
  "error": {
    "code": -32603,
    "message": "Error interno del servidor",
    "data": "descripción del error"
  },
  "id": null
}
```

### Cadena de errores del HttpHotelRepository

```
httpx.HTTPStatusError  →  HotelRepositoryError("API respondió con status XXX")
httpx.RequestError     →  HotelRepositoryError("Error de conexión con la API")
```

Todas las excepciones preservan la `cause` original para trazabilidad.

---

## 13. Instalación y ejecución

### Requisitos

- **Python 3.11+** instalado y en el PATH
- **Node.js 18+** (solo si deseas usar MCP Inspector para pruebas)
- **Windows 11** (compatible; sin dependencias de Unix)

### Instalación

```powershell
# Navegar al directorio del proyecto
cd "c:\Users\z-coo\OneDrive\Escritorio\MCP lab"

# Crear entorno virtual
python -m venv .venv

# Activar entorno virtual
.\.venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt
```

### Ejecución

```powershell
# Con el entorno virtual activado:
python -m hotel_mcp_server.main
```

**Salida esperada:**

```
2026-02-17 02:30:00 | INFO     | __main__ | ============================================================
2026-02-17 02:30:00 | INFO     | __main__ |   Hotel Availability MCP Server
2026-02-17 02:30:00 | INFO     | __main__ |   Transporte: SSE (Server-Sent Events)
2026-02-17 02:30:00 | INFO     | __main__ |   Host: 127.0.0.1:8000
2026-02-17 02:30:00 | INFO     | __main__ |   Mock: True
2026-02-17 02:30:00 | INFO     | __main__ | ============================================================
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

---

## 14. Pruebas con MCP Inspector

MCP Inspector es una herramienta web interactiva para probar servidores MCP.

### Iniciar el Inspector

```powershell
npx @modelcontextprotocol/inspector
```

Se abrirá en `http://localhost:6274`.

### Conectar al servidor

1. **Transport Type**: seleccionar **Streamable HTTP**
2. **URL**: `http://127.0.0.1:8000/mcp`
3. Clic en **Connect**

### Probar la herramienta

1. Ir a la pestaña **Tools**
2. Clic en **List Tools** → aparece `buscar_hoteles`
3. Seleccionar `buscar_hoteles`
4. Rellenar los parámetros:
   - `destino`: `Cancún`
   - `fecha_entrada`: `2026-03-01`
   - `fecha_salida`: `2026-03-05`
   - `estrellas`: `5`
5. Clic en **Run Tool**
6. Ver la respuesta JSON con los hoteles encontrados

### Nota sobre los logs 404

Es normal ver estas líneas en los logs del servidor:

```
GET /.well-known/oauth-protected-resource/sse  404 Not Found
GET /.well-known/oauth-authorization-server    404 Not Found
GET /.well-known/openid-configuration          404 Not Found
```

Son peticiones del Inspector buscando configuración OAuth. Al no encontrarla, continúa sin autenticación. **No son errores.**

---

## 15. Integración con clientes MCP

### Claude Desktop

Agregar al archivo de configuración de Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "hotel-availability": {
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

### VS Code (Copilot)

Agregar al archivo `.vscode/mcp.json` del workspace:

```json
{
  "servers": {
    "hotel-availability": {
      "type": "http",
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

### SSE legacy (clientes antiguos)

Para clientes que solo soporten SSE:

```json
{
  "mcpServers": {
    "hotel-availability": {
      "url": "http://127.0.0.1:8000/sse"
    }
  }
}
```

---

## 16. Catálogo de datos mock

Cuando `HOTEL_MCP_USE_MOCK=true`, el sistema dispone de **8 hoteles** de demostración:

| Hotel | Ciudad | País | Estrellas | Amenidades |
|-------|--------|------|-----------|-----------|
| Hotel Sol Caribe | Cancún | México | ⭐⭐⭐⭐⭐ | wifi, piscina, spa, restaurante, bar |
| Posada del Lago | Buenos Aires | Argentina | ⭐⭐⭐ | wifi, desayuno_incluido, aire_acondicionado |
| Gran Hotel Meliá | Madrid | España | ⭐⭐⭐⭐ | wifi, gimnasio, restaurante, spa |
| Resort Playa Dorada | Cancún | México | ⭐⭐⭐⭐ | wifi, piscina, restaurante, pet_friendly |
| Hotel Boutique La Rosa | Madrid | España | ⭐⭐⭐ | wifi, desayuno_incluido, bar |
| NH Collection Bogotá | Bogotá | Colombia | ⭐⭐⭐⭐⭐ | wifi, gimnasio, spa, restaurante, estacionamiento |
| Hilton Lima Miraflores | Lima | Perú | ⭐⭐⭐⭐⭐ | wifi, piscina, gimnasio, restaurante, bar |
| Hostal El Viajero | Cuenca | Ecuador | ⭐⭐ | wifi, desayuno_incluido |

### Lógica de filtrado del MockRepository

1. **Destino**: búsqueda parcial case-insensitive en `ciudad` y `pais`. Buscar "méx" encuentra Cancún.
2. **Estrellas**: coincidencia exacta si se especifica.
3. **Amenities**: las amenidades del hotel deben contener TODAS las solicitadas (subset check).
4. **Precio**: generado aleatoriamente entre $50 y $500 USD por noche.
5. **Habitaciones disponibles**: generadas aleatoriamente entre 1 y 15.

---

## 17. Extensibilidad

### Agregar un nuevo repositorio

1. Crear una clase que implemente `HotelRepository`:

```python
# infrastructure/repositories/graphql_repository.py
from hotel_mcp_server.domain.repositories import HotelRepository

class GraphQLHotelRepository(HotelRepository):
    async def buscar_disponibilidad(self, destino, fecha_entrada, fecha_salida, estrellas=None, amenities=None):
        # Tu implementación aquí
        ...
```

2. Registrarlo en `main.py`:

```python
from hotel_mcp_server.infrastructure.repositories.graphql_repository import GraphQLHotelRepository

def _create_repository():
    return GraphQLHotelRepository(endpoint="https://...")
```

### Agregar una nueva herramienta MCP

1. Definir el caso de uso en `application/`
2. Registrar la herramienta en `infrastructure/mcp/tools.py`:

```python
@server.list_tools()
async def list_tools():
    return [
        Tool(name="buscar_hoteles", ...),
        Tool(name="reservar_hotel", ...),    # Nueva herramienta
    ]

@server.call_tool()
async def call_tool(name, arguments):
    if name == "buscar_hoteles":
        ...
    elif name == "reservar_hotel":
        ...  # Delegar al nuevo caso de uso
```

---

## 18. Glosario

| Término | Definición |
|---------|-----------|
| **ASGI** | Asynchronous Server Gateway Interface. Estándar Python para servidores web asíncronos. |
| **Clean Architecture** | Patrón arquitectónico donde las dependencias apuntan hacia el dominio. Las capas externas dependen de las internas. |
| **Composition Root** | Lugar donde se ensamblan todas las dependencias. Único punto que conoce las implementaciones concretas (`main.py`). |
| **DTO** | Data Transfer Object. Estructura para mover datos entre capas sin lógica de negocio. |
| **Frozen model** | Modelo Pydantic inmutable (`frozen=True`). Una vez creado, sus campos no se pueden modificar. |
| **JSON-RPC** | Remote Procedure Call con JSON. Protocolo de mensajería que MCP usa internamente. |
| **MCP** | Model Context Protocol. Protocolo abierto para conectar modelos de IA con herramientas externas. |
| **Port** | Interfaz abstracta que define un contrato (ej: `HotelRepository`). Del patrón Ports & Adapters. |
| **Adapter** | Implementación concreta de un port (ej: `MockHotelRepository`, `HttpHotelRepository`). |
| **SSE** | Server-Sent Events. Protocolo HTTP unidireccional (server → client) para streaming. |
| **Streamable HTTP** | Transporte MCP moderno que usa un solo endpoint (`/mcp`) con POST, GET y DELETE. |
| **Tool** | Función que un servidor MCP expone para que los modelos de IA la invoquen. |
| **Transport** | Mecanismo de comunicación entre cliente y servidor MCP (SSE o Streamable HTTP). |
