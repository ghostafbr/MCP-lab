# CLAUDE.md — Memoria del Proyecto
## Travel MCP Server (v2.0)

> Este archivo es contexto de desarrollo para Claude Code. Contiene las decisiones de arquitectura, convenciones y patrones establecidos en este proyecto.

---

## Qué es este proyecto

**Plataforma MCP (Model Context Protocol)** multi-producto para búsqueda de viajes. Expone 9 herramientas a modelos de IA para buscar hoteles, vuelos, actividades, paquetes completos y utilidades de viaje. Construido con **Clean Architecture**, **ToolRegistry pattern** y principios **SOLID** en Python 3.11+ para Windows 11.

- **Documentación técnica:** `DOCUMENTATION.md`
- **Big picture de arquitectura:** `ARCHITECTURE.md`
- **README de inicio rápido:** `README.md`

---

## Comandos esenciales

```powershell
# Activar entorno virtual (siempre primero)
.\.venv\Scripts\Activate.ps1

# Ejecutar el servidor
python -m hotel_mcp_server.main

# Instalar nuevas dependencias
pip install <paquete> && pip freeze > requirements.txt
```

Servidor en `http://127.0.0.1:8000`. Endpoints: `/mcp` (Streamable HTTP), `/sse` (legado), `/messages` (legado), `/health`.

---

## Las 9 herramientas MCP expuestas

| Tool | Tipo | Producto |
|------|------|---------|
| `buscar_hoteles` | Búsqueda | Hoteles |
| `buscar_vuelos` | Búsqueda | Vuelos |
| `buscar_actividades` | Búsqueda | Actividades |
| `buscar_paquete_viaje` | Orquestación | Hoteles + Vuelos + Actividades |
| `obtener_info_destino` | Información | Estático |
| `convertir_moneda` | Utilidad | Estático |
| `calcular_presupuesto_viaje` | Utilidad | Estático |
| `verificar_requisitos_visa` | Información | Estático |
| `lista_equipaje_viaje` | Utilidad | Estático |

---

## Arquitectura: Clean Architecture × ToolRegistry

**Regla fundamental: las dependencias siempre apuntan hacia adentro. Nunca al revés.**

```
domain/<producto>/          ← NÚCLEO. Sin dependencias externas.
application/<producto>/     ← Casos de uso. Solo depende de domain/.
infrastructure/             ← Frameworks, HTTP, MCP SDK, repositorios concretos.
  ├── mcp/registry.py       ← ToolRegistry — el eje central del sistema
  ├── mcp/tools/<prod>.py   ← Un archivo por producto, registra en el registry
  └── repositories/<prod>/  ← Implementaciones concretas por producto
```

**Clave: `ToolRegistry` (no modificar `server.py` para agregar tools)**
El MCP SDK solo permite registrar `list_tools` y `call_tool` una vez. El `ToolRegistry` centraliza todas las tools en un dict y `server.py` solo delega en él. Para agregar una nueva herramienta nunca se toca `server.py`.

---

## Mapa de archivos clave

| Archivo | Responsabilidad |
|---------|----------------|
| `main.py` | Composition Root — instancia todo, registra en ToolRegistry, arranca |
| `config.py` | Settings con prefijo `TRAVEL_MCP_`, flags por producto |
| `infrastructure/mcp/registry.py` | `ToolRegistry` — catálogo y dispatcher de todas las tools |
| `infrastructure/mcp/server.py` | Factory `create_mcp_server(registry)` — solo conecta registry al MCP SDK |
| `infrastructure/delivery/app.py` | FastAPI + CORS + Streamable HTTP + SSE |
| `domain/<prod>/entities.py` | Entidades de negocio (frozen Pydantic v2) |
| `domain/<prod>/repositories.py` | Interfaces ABC + `XxxRepositoryError` |
| `application/<prod>/dtos.py` | Request/Response DTOs (Pydantic v2 con validators) |
| `application/<prod>/use_cases.py` | `SearchXxxUseCase.execute()` — orquesta, no implementa |
| `application/paquetes/use_cases.py` | `SearchPaqueteUseCase` — único orquestador multi-producto |
| `infrastructure/repositories/<prod>/` | `MockXxxRepository` + `HttpXxxRepository` por producto |
| `infrastructure/mcp/tools/<prod>_tools.py` | `register_xxx_tools(registry, use_case)` por producto |
| `infrastructure/mcp/tools/info_tools.py` | 5 tools estáticas — no requieren repositorio |

---

## Convenciones y patrones establecidos

### Agregar un nuevo producto (ej: cruceros)
1. `domain/cruceros/entities.py` + `repositories.py` — entidades frozen + ABC
2. `application/cruceros/dtos.py` + `use_cases.py` — DTO + use case
3. `infrastructure/repositories/cruceros/cruero_api_repository.py` — mock
4. `infrastructure/mcp/tools/cruceros_tools.py` — `register_crucero_tools(registry, uc)`
5. `main.py` — 5 líneas: instanciar repo → use case → `register_crucero_tools(registry, uc)`
6. `config.py` — añadir flag `cruceros_enabled: bool = True`

**No tocar:** `server.py`, `registry.py`, `app.py`, ni otros productos.

### Agregar una nueva tool estática (sin repositorio)
1. Añadir su `Tool` definition + handler async en `info_tools.py`
2. Llamar `registry.register(tool, handler)` al final de `register_info_tools()`

### Inyección de dependencias
- **Solo `main.py` instancia implementaciones concretas** (MockXxx, HttpXxx)
- Los use cases reciben la ABC (`XxxRepository`), nunca la implementación
- `ToolRegistry` se crea en `main.py` y se pasa a `create_mcp_server(registry)`

### Manejo de errores en handlers de tools
Siempre 3 niveles, siempre retornar `TextContent` (nunca lanzar):
```python
except ValidationError:        # Nivel 1: input inválido
except XxxRepositoryError:     # Nivel 2: fallo de datos
except Exception:              # Nivel 3: cualquier otro
```

### Modelos de dominio
- Entidades: `BaseModel` con `model_config = {"frozen": True}` — **inmutables**
- DTOs: `BaseModel` de Pydantic v2 con `@model_validator` para validaciones cruzadas
- Normalización de búsqueda: usar `_normalizar()` (quita tildes) en todos los mock repos

### Configuración
- Prefijo de env vars: `TRAVEL_MCP_`
- Acceder siempre via `settings.<campo>` (singleton en `config.py`)
- Variables de entorno anteriores: `HOTEL_MCP_*` → `TRAVEL_MCP_*`

---

## Stack tecnológico

| Componente | Tecnología | Versión mínima |
|------------|------------|----------------|
| Runtime | Python | 3.11+ |
| HTTP Server | FastAPI + uvicorn | 0.115 / 0.32 |
| MCP Protocol | mcp SDK (Anthropic) | 1.1.0 |
| HTTP Client | httpx (async) | 0.27 |
| Validación | Pydantic v2 | 2.9 |
| Config | pydantic-settings | 2.6 |
| SSE | sse-starlette | 2.1 |

---

## Variables de entorno (prefijo TRAVEL_MCP_)

| Variable | Default | Descripción |
|----------|---------|-------------|
| `TRAVEL_MCP_HOST` | `127.0.0.1` | Bind address |
| `TRAVEL_MCP_PORT` | `8000` | Puerto |
| `TRAVEL_MCP_LOG_LEVEL` | `INFO` | Nivel de logs |
| `TRAVEL_MCP_HOTELES_ENABLED` | `true` | Habilitar producto hoteles |
| `TRAVEL_MCP_VUELOS_ENABLED` | `true` | Habilitar producto vuelos |
| `TRAVEL_MCP_ACTIVIDADES_ENABLED` | `true` | Habilitar producto actividades |
| `TRAVEL_MCP_HOTELES_USE_MOCK` | `true` | Mock vs API real (hoteles) |
| `TRAVEL_MCP_HOTELES_API_URL` | `https://api.example.com` | URL API de hoteles |
| `TRAVEL_MCP_HOTELES_API_KEY` | *(vacío)* | Bearer token API hoteles |
| `TRAVEL_MCP_HOTELES_API_TIMEOUT` | `30.0` | Timeout HTTP en segundos |

---

## Datos mock disponibles

**Hoteles** (8, en 5 ciudades): Cancún×2, Madrid×2, Buenos Aires×1, Bogotá×1, Lima×1, Cuenca×1

**Vuelos** (10 rutas): Madrid↔Buenos Aires, Bogotá↔Cancún, Lima↔Madrid, Cancún↔Madrid, Madrid↔Bogotá, Buenos Aires↔Bogotá, Lima↔Cuenca, Buenos Aires↔Lima, Madrid↔Cancún, Bogotá↔Lima

**Actividades** (10, en 5 ciudades): Bogotá×2, Cancún×2, Buenos Aires×2, Cuenca×1, Lima×2, Madrid×1

Filtros: búsqueda normalizada sin tildes (case-insensitive, parcial en ciudad/país).

---

## Qué NO hacer

- **No importar** implementaciones concretas desde `domain/` o `application/`
- **No tocar `server.py`** para agregar herramientas — usar `registry.register()` desde `tools/<prod>.py`
- **No duplicar** lógica de validación — Pydantic en DTOs es la única fuente de verdad
- **No hardcodear** configuración fuera de `config.py`
- **No lanzar excepciones** desde handlers de tools — siempre retornar `TextContent`
- **No registrar** dos tools con el mismo nombre — `ToolRegistry.register()` lanza `ValueError`
