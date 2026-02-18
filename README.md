# Travel MCP Platform

Servidor MCP (Model Context Protocol) para búsqueda de **hoteles, vuelos, actividades y paquetes de viaje**, implementado con **Clean Architecture**, principios **SOLID** y transporte **Streamable HTTP**.

## Arquitectura

```
travel_mcp/
│
├── domain/                         # 🔵 DOMINIO (núcleo)
│   ├── hotels/                     #    Hotel, HotelAvailability, HotelRepository
│   ├── flights/                    #    Flight, FlightAvailability, FlightRepository
│   └── activities/                 #    Activity, ActivityAvailability, ActivityRepository
│
├── application/                    # 🟢 APLICACIÓN (casos de uso)
│   ├── hotels/                     #    SearchHotelsUseCase + DTOs
│   ├── flights/                    #    SearchFlightsUseCase + DTOs
│   ├── activities/                 #    SearchActivitiesUseCase + DTOs
│   └── packages/                   #    SearchPackageUseCase (orquesta los 3)
│
├── infrastructure/                 # 🟠 INFRAESTRUCTURA (adaptadores)
│   ├── repositories/
│   │   ├── hotels/                 #    Mock + HttpHotelRepository
│   │   ├── flights/                #    MockFlightRepository
│   │   └── activities/             #    MockActivityRepository
│   ├── mcp/
│   │   ├── registry.py             #    ToolRegistry (registro centralizado)
│   │   ├── server.py               #    Fábrica del servidor MCP
│   │   └── tools/                  #    hotels/flights/activities/packages/info tools
│   └── delivery/
│       └── app.py                  #    FastAPI + Streamable HTTP
│
├── config.py                       #    Configuración (pydantic-settings, prefijo TRAVEL_MCP_)
└── main.py                         #    Punto de entrada (Composition Root)
```

## Flujo de una petición

```
Cliente MCP (IA)
    │
    └─ POST /mcp    → Streamable HTTP (JSON-RPC: tools/call "search_hotels")
         │
         ▼
    FastAPI + StreamableHTTPSessionManager
         │
         ▼
    ToolRegistry.dispatch("search_hotels") → SearchHotelsUseCase
         │
         ▼
    HotelRepository (interfaz)
         │
    ┌────┴────┐
    ▼          ▼
MockRepo   HttpRepo (httpx)
(demo)     (API real)
    │
    ▼
SearchHotelsResponse → JSON al cliente
```

## Principios SOLID aplicados

| Principio | Aplicación |
|-----------|-----------|
| **SRP** | Cada módulo tiene una única responsabilidad: las tools solo registran herramientas, `app.py` solo maneja transporte HTTP, los use cases solo orquestan lógica de negocio. |
| **OCP** | Se pueden añadir nuevos repositorios o productos sin modificar código existente; basta con registrar en el `ToolRegistry`. |
| **LSP** | `MockHotelRepository` y `HttpHotelRepository` son intercambiables; ambos cumplen el contrato `HotelRepository`. |
| **ISP** | Cada interfaz de repositorio es pequeña y cohesiva (un solo método de búsqueda). |
| **DIP** | Los use cases dependen de las abstracciones (puertos), no de implementaciones concretas. La composición ocurre en `main.py`. |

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
python -m travel_mcp.main
```

El servidor se levantará en `http://127.0.0.1:8000` con los endpoints:

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/mcp` | GET / POST / DELETE | Streamable HTTP (único transporte soportado) |
| `/health` | GET | Health check |

### MCP Inspector

Con el servidor en marcha, puedes inspeccionarlo visualmente con el MCP Inspector:

```bash
npx @modelcontextprotocol/inspector
```

Esto abre una interfaz web en `http://localhost:6274`. En ella:

1. Selecciona el tipo de transporte **Streamable HTTP** y la URL:

   ```
   http://127.0.0.1:8000/mcp
   ```

2. Haz clic en **Connect**.
3. Ve a la pestaña **Tools** → lista las 9 herramientas disponibles.
4. Selecciona una herramienta, rellena los parámetros y ejecuta.

### Variables de entorno

Todas usan el prefijo `TRAVEL_MCP_`. Se pueden definir en un archivo `.env` en la raíz del proyecto.

| Variable | Default | Descripción |
|----------|---------|-------------|
| `TRAVEL_MCP_HOST` | `127.0.0.1` | Host de escucha |
| `TRAVEL_MCP_PORT` | `8000` | Puerto de escucha |
| `TRAVEL_MCP_LOG_LEVEL` | `INFO` | Nivel de log |
| `TRAVEL_MCP_HOTELS_ENABLED` | `true` | Habilitar producto Hoteles |
| `TRAVEL_MCP_FLIGHTS_ENABLED` | `true` | Habilitar producto Vuelos |
| `TRAVEL_MCP_ACTIVITIES_ENABLED` | `true` | Habilitar producto Actividades |
| `TRAVEL_MCP_HOTELS_USE_MOCK` | `true` | Usar datos mock para hoteles |
| `TRAVEL_MCP_HOTELS_API_URL` | `https://api.example.com` | URL de API real de hoteles |
| `TRAVEL_MCP_HOTELS_API_KEY` | *(vacío)* | API key para API real de hoteles |
| `TRAVEL_MCP_HOTELS_API_TIMEOUT` | `30.0` | Timeout en segundos para API de hoteles |

## Configuración en un cliente MCP

Ejemplo de configuración para conectar desde un cliente MCP (como Claude Desktop o VS Code):

```json
{
  "mcpServers": {
    "travel-mcp": {
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

## Herramientas disponibles (9)

| Herramienta | Descripción |
|-------------|-------------|
| `search_hotels` | Disponibilidad de hoteles por destino y fechas |
| `search_flights` | Vuelos disponibles entre origen y destino |
| `search_activities` | Actividades y tours en un destino |
| `search_travel_package` | Paquete completo (vuelo + hotel + actividades) |
| `get_destination_info` | Información general de un destino turístico |
| `convert_currency` | Conversión entre divisas |
| `calculate_travel_budget` | Estimación de presupuesto total |
| `check_visa_requirements` | Requisitos de visa entre dos países |
| `get_packing_list` | Lista personalizada de equipaje |

### `search_hotels`

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `destination` | string | ✅ | Ciudad o región (ej: "Cancún") |
| `check_in` | date | ✅ | Fecha de entrada (YYYY-MM-DD) |
| `check_out` | date | ✅ | Fecha de salida (YYYY-MM-DD) |
| `stars` | int (1-5) | ❌ | Categoría de estrellas |
| `amenities` | string[] | ❌ | Amenidades: `pool`, `gym`, `parking`, `air_conditioning`, `breakfast_included` |

### `search_flights`

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `origin` | string | ✅ | Ciudad o código de aeropuerto de origen |
| `destination` | string | ✅ | Ciudad o código de aeropuerto de destino |
| `departure_date` | date | ✅ | Fecha de salida (YYYY-MM-DD) |
| `return_date` | date | ❌ | Fecha de regreso (YYYY-MM-DD) |
| `passengers` | int | ❌ | Número de pasajeros (default: 1) |
| `flight_class` | string | ❌ | Clase: `economy`, `business`, `first` |

### `search_activities`

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `destination` | string | ✅ | Ciudad o región |
| `activity_date` | date | ✅ | Fecha de la actividad (YYYY-MM-DD) |
| `category` | string | ❌ | `cultural_tour`, `adventure`, `gastronomy`, `nature`, `water_sports`, `wellness` |
| `max_price_per_person` | number | ❌ | Precio máximo por persona en USD |

### `search_travel_package`

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `origin` | string | ✅ | Ciudad de origen |
| `destination` | string | ✅ | Ciudad de destino |
| `check_in` | date | ✅ | Fecha de entrada (YYYY-MM-DD) |
| `check_out` | date | ✅ | Fecha de salida (YYYY-MM-DD) |
| `passengers` | int | ❌ | Número de pasajeros (default: 1) |
| `include_activities` | bool | ❌ | Incluir actividades en la búsqueda (default: true) |

### `get_destination_info`

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `destination` | string | ✅ | Nombre de la ciudad o país |

### `convert_currency`

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `amount` | number | ✅ | Monto a convertir |
| `from_currency` | string | ✅ | Moneda origen (ej: "USD") |
| `to_currency` | string | ✅ | Moneda destino (ej: "EUR") |

### `calculate_travel_budget`

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `destination` | string | ✅ | Ciudad de destino |
| `duration_days` | int | ✅ | Duración del viaje en días |
| `passengers` | int | ✅ | Número de viajeros |
| `climate` | string | ❌ | `warm`, `mild`, `cold` |
| `hotel_price_per_night` | number | ❌ | Precio por noche en USD |
| `nights` | int | ❌ | Número de noches |
| `flight_total_price` | number | ❌ | Precio total de vuelos en USD |

### `check_visa_requirements`

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `origin_country` | string | ✅ | País de origen del viajero |
| `destination_country` | string | ✅ | País de destino |

### `get_packing_list`

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `destination` | string | ✅ | Ciudad o país de destino |
| `duration_days` | int | ✅ | Duración del viaje en días |
| `climate` | string | ✅ | `warm`, `mild`, `cold` |
| `activities` | string[] | ❌ | `adventure`, `water_activities`, `cultural_activities`, `gastronomy_activities`, `wellness_activities` |

## Ejemplos de uso

### Buscar hotel en Cancún

```json
{
  "tool": "search_hotels",
  "arguments": {
    "destination": "Cancún",
    "check_in": "2026-03-01",
    "check_out": "2026-03-05",
    "stars": 5,
    "amenities": ["pool", "breakfast_included"]
  }
}
```

### Buscar vuelo Madrid → Buenos Aires

```json
{
  "tool": "search_flights",
  "arguments": {
    "origin": "Madrid",
    "destination": "Buenos Aires",
    "departure_date": "2026-03-01",
    "return_date": "2026-03-10",
    "passengers": 2,
    "flight_class": "economy"
  }
}
```

### Buscar actividades en Bogotá

```json
{
  "tool": "search_activities",
  "arguments": {
    "destination": "Bogotá",
    "activity_date": "2026-03-02",
    "category": "cultural_tour",
    "max_price_per_person": 50
  }
}
```

### Paquete completo Lima

```json
{
  "tool": "search_travel_package",
  "arguments": {
    "origin": "Madrid",
    "destination": "Lima",
    "check_in": "2026-03-01",
    "check_out": "2026-03-08",
    "passengers": 2,
    "include_activities": true
  }
}
```

### Convertir USD a EUR

```json
{
  "tool": "convert_currency",
  "arguments": {
    "amount": 1500,
    "from_currency": "USD",
    "to_currency": "EUR"
  }
}
```

### Requisitos de visa (Colombia → España)

```json
{
  "tool": "check_visa_requirements",
  "arguments": {
    "origin_country": "Colombia",
    "destination_country": "España"
  }
}
```

### Lista de equipaje para viaje de aventura

```json
{
  "tool": "get_packing_list",
  "arguments": {
    "destination": "Cusco",
    "duration_days": 7,
    "climate": "cold",
    "activities": ["adventure", "cultural_activities"]
  }
}
```
