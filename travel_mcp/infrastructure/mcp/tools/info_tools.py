"""
Infrastructure Layer – Information and utility MCP tools.

Registers 5 static tools that require no repository:
  - get_destination_info:     General information about a destination.
  - convert_currency:         Conversion between currencies.
  - calculate_travel_budget:  Total estimated budget calculation.
  - check_visa_requirements:  Visa requirements between two countries.
  - get_packing_list:         Packing list by destination and activities.

Principles applied:
  - SRP: each tool has a single, well-defined purpose.
  - OCP: adding a new tool means adding one function and calling registry.register().
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from travel_mcp.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Static reference data
# ─────────────────────────────────────────────────────────────────────────────

_DESTINATION_INFO: dict[str, dict] = {
    "cancún": {
        "city": "Cancún", "country": "México",
        "description": "Ciudad costera en el Caribe mexicano, famosa por sus playas de arena blanca, el arrecife mesoamericano y la zona hotelera de clase mundial.",
        "climate": "Tropical húmedo. Temp. media 27°C. Temporada de huracanes: junio-noviembre.",
        "local_currency": "Peso Mexicano (MXN)", "approximate_usd_rate": "1 USD ≈ 17 MXN",
        "timezone": "UTC-5 (CST)",
        "best_time_to_visit": "Diciembre a abril (temporada seca y fresca)",
        "official_language": "Español",
        "top_attractions": ["Zona Hotelera", "Chichén Itzá", "Isla Mujeres", "Arrecife Mesoamericano", "Cenotes"],
    },
    "madrid": {
        "city": "Madrid", "country": "España",
        "description": "Capital de España y centro cultural de Europa. Ofrece museos de primer nivel, gastronomía excepcional, vida nocturna vibrante y arquitectura histórica.",
        "climate": "Mediterráneo continental. Veranos calurosos (35°C+), inviernos fríos (5°C).",
        "local_currency": "Euro (EUR)", "approximate_usd_rate": "1 USD ≈ 0.92 EUR",
        "timezone": "UTC+1 (CET) / UTC+2 (CEST en verano)",
        "best_time_to_visit": "Marzo-mayo y septiembre-octubre (clima templado)",
        "official_language": "Español",
        "top_attractions": ["Museo del Prado", "Parque del Retiro", "Palacio Real", "Mercado de San Miguel", "Gran Vía"],
    },
    "buenos aires": {
        "city": "Buenos Aires", "country": "Argentina",
        "description": "La París de Sudamérica. Mezcla única de cultura europea y latinoamericana, famosa por el tango, la gastronomía, la arquitectura y su vida cultural intensa.",
        "climate": "Templado. Veranos (dic-feb) cálidos 30°C, inviernos (jun-ago) frescos 10°C.",
        "local_currency": "Peso Argentino (ARS)", "approximate_usd_rate": "Variable — consultar tasa oficial y blue",
        "timezone": "UTC-3 (ART)",
        "best_time_to_visit": "Septiembre-noviembre y marzo-mayo (primavera/otoño suaves)",
        "official_language": "Español",
        "top_attractions": ["La Boca", "San Telmo", "Recoleta", "Teatro Colón", "Puerto Madero"],
    },
    "bogotá": {
        "city": "Bogotá", "country": "Colombia",
        "description": "Capital de Colombia ubicada a 2.600 m de altitud. Centro histórico colonial, museos de oro únicos en el mundo y una escena gastronómica emergente.",
        "climate": "Andino fresco. Temp. media 14°C todo el año. Lluvias: marzo-mayo y oct-nov.",
        "local_currency": "Peso Colombiano (COP)", "approximate_usd_rate": "1 USD ≈ 4.000 COP",
        "timezone": "UTC-5 (COT)",
        "best_time_to_visit": "Diciembre-febrero y julio-agosto (temporada seca)",
        "official_language": "Español",
        "top_attractions": ["La Candelaria", "Museo del Oro", "Monserrate", "Usaquén", "Zona Rosa"],
    },
    "lima": {
        "city": "Lima", "country": "Perú",
        "description": "Capital gastronómica de América Latina. Puerta de entrada a Machu Picchu, con arqueología precolombina, cocina de clase mundial y distritos coloniales.",
        "climate": "Desértico costero. Gris y húmedo (jun-nov), soleado en verano (dic-may). Temp. 15-25°C.",
        "local_currency": "Sol Peruano (PEN)", "approximate_usd_rate": "1 USD ≈ 3.75 PEN",
        "timezone": "UTC-5 (PET)",
        "best_time_to_visit": "Diciembre-abril (verano soleado)",
        "official_language": "Español",
        "top_attractions": ["Miraflores", "Barranco", "Larco Mar", "Huaca Pucllana", "Circuito Mágico del Agua"],
    },
    "cuenca": {
        "city": "Cuenca", "country": "Ecuador",
        "description": "Ciudad Patrimonio de la Humanidad en los Andes ecuatorianos. Conocida por su arquitectura colonial, artesanía en paja toquilla y paisajes andinos impresionantes.",
        "climate": "Andino templado. Temp. media 15°C. Lluvias: febrero-mayo.",
        "local_currency": "Dólar Estadounidense (USD)",
        "timezone": "UTC-5 (ECT)",
        "best_time_to_visit": "Junio-agosto (verano andino seco y soleado)",
        "official_language": "Español",
        "top_attractions": ["Centro Histórico", "Parque Cajas", "Mercado 10 de Agosto", "Ingapirca", "Museo Pumapungo"],
    },
}

_EXCHANGE_RATES: dict[str, float] = {
    # Approximate rates relative to USD (1 USD = X currency)
    "USD": 1.0,
    "EUR": 0.92,
    "MXN": 17.0,
    "ARS": 1000.0,
    "COP": 4000.0,
    "PEN": 3.75,
    "BRL": 5.0,
    "CLP": 950.0,
    "UYU": 39.0,
    "BOB": 6.9,
    "PYG": 7300.0,
    "GBP": 0.79,
    "CAD": 1.36,
    "JPY": 150.0,
}

_VISA_REQUIREMENTS: dict[tuple[str, str], dict] = {
    # Format: (origin_country, destination_country) → info
    ("colombia", "españa"): {
        "requires_visa": False,
        "visa_type": "Not required",
        "max_stay_days": 90,
        "required_documents": ["Pasaporte vigente", "Seguro de viaje", "Comprobante de hospedaje", "Fondos suficientes"],
        "note": "Ciudadanos colombianos pueden ingresar a España sin visa por 90 días dentro de un período de 180 días.",
    },
    ("argentina", "españa"): {
        "requires_visa": False,
        "visa_type": "Not required",
        "max_stay_days": 90,
        "required_documents": ["Pasaporte vigente o DNI argentino", "Seguro de viaje recomendado"],
        "note": "Acceso libre a España y toda la zona Schengen por 90 días.",
    },
    ("mexico", "españa"): {
        "requires_visa": False,
        "visa_type": "Not required",
        "max_stay_days": 90,
        "required_documents": ["Pasaporte vigente", "Comprobante de regreso", "Hospedaje reservado"],
        "note": "México tiene acuerdo de libre circulación con España.",
    },
    ("peru", "españa"): {
        "requires_visa": False,
        "visa_type": "Not required",
        "max_stay_days": 90,
        "required_documents": ["Pasaporte vigente", "Seguro médico de viaje", "Reserva de hotel"],
        "note": "Peruanos pueden ingresar a España sin visa por hasta 90 días.",
    },
    ("colombia", "mexico"): {
        "requires_visa": False,
        "visa_type": "Not required",
        "max_stay_days": 180,
        "required_documents": ["Pasaporte vigente", "Comprobante de regreso"],
        "note": "Colombia y México tienen acuerdo de libre tránsito.",
    },
    ("argentina", "peru"): {
        "requires_visa": False,
        "visa_type": "Not required",
        "max_stay_days": 90,
        "required_documents": ["Pasaporte o DNI argentino vigente"],
        "note": "Acceso libre por acuerdos del MERCOSUR y Comunidad Andina.",
    },
}

_PACKING_ITEMS: dict[str, list[str]] = {
    "essentials": [
        "Pasaporte / documento de identidad vigente",
        "Seguro de viaje con cobertura médica",
        "Tarjetas de crédito/débito internacionales",
        "Efectivo en moneda local",
        "Cargadores y adaptadores de enchufe",
        "Medicamentos personales y botiquín básico",
        "Copia digital y física de documentos importantes",
    ],
    "technology": [
        "Smartphone desbloqueado (SIM local o eSIM)",
        "Power bank",
        "Auriculares",
        "Cámara fotográfica o mejora del smartphone",
    ],
    "warm_weather": [
        "Ropa ligera de secado rápido",
        "Ropa de baño y pareo",
        "Protector solar SPF 50+",
        "Repelente de insectos",
        "Gafas de sol polarizadas",
        "Sombrero o gorra",
        "Sandalias cómodas",
    ],
    "mild_weather": [
        "Capas de ropa (camisetas + suéter + chaqueta ligera)",
        "Pantalones versátiles",
        "Zapatos cómodos para caminar",
        "Impermeable compacto",
    ],
    "cold_weather": [
        "Abrigo grueso",
        "Capas térmicas (base + intermedia + exterior)",
        "Guantes y bufanda",
        "Botas impermeables",
        "Gorro de lana",
    ],
    "adventure_activities": [
        "Botas de trekking con buen agarre",
        "Mochila de día (20-30L)",
        "Bastones de trekking (plegables)",
        "Ropa térmica de compresión",
        "Botella de agua reutilizable con filtro",
        "Linterna frontal con pilas extra",
        "Snacks energéticos",
    ],
    "water_activities": [
        "Traje de baño extra",
        "Toalla de microfibra",
        "Zapatos de agua",
        "Bolsa impermeable",
        "Crema solar resistente al agua",
    ],
    "cultural_activities": [
        "Ropa respetuosa (hombros y rodillas cubiertos para templos/iglesias)",
        "Cuaderno de notas",
        "Guía de viaje o app offline",
    ],
    "gastronomy_activities": [
        "Antiácidos y probióticos preventivos",
        "Lista de alergias alimentarias en el idioma local",
    ],
    "wellness_activities": [
        "Ropa de yoga o fitness",
        "Esterilla compacta de viaje",
        "Aceites esenciales personales",
    ],
}


# ─────────────────────────────────────────────────────────────────────────────
# Tool definitions
# ─────────────────────────────────────────────────────────────────────────────

_GET_DESTINATION_INFO_TOOL = Tool(
    name="get_destination_info",
    description=(
        "Provides general information about a tourist destination: description, climate, "
        "local currency, timezone, best time to visit and official language. "
        "Useful for contextualizing hotel, flight and activity searches."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "destination": {
                "type": "string",
                "description": "City or destination name (e.g. 'Cancún', 'Madrid', 'Buenos Aires')",
                "minLength": 2,
            }
        },
        "required": ["destination"],
    },
)

_CONVERT_CURRENCY_TOOL = Tool(
    name="convert_currency",
    description=(
        "Converts an amount between two currencies using approximate exchange rates. "
        "Supported currencies: USD, EUR, MXN, ARS, COP, PEN, BRL, CLP, UYU, GBP, CAD, JPY."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "amount": {
                "type": "number",
                "exclusiveMinimum": 0,
                "description": "Amount to convert",
            },
            "from_currency": {
                "type": "string",
                "description": "ISO 4217 source currency code (e.g. 'USD', 'EUR', 'MXN')",
                "minLength": 3,
                "maxLength": 3,
            },
            "to_currency": {
                "type": "string",
                "description": "ISO 4217 target currency code (e.g. 'COP', 'ARS', 'PEN')",
                "minLength": 3,
                "maxLength": 3,
            },
        },
        "required": ["amount", "from_currency", "to_currency"],
    },
)

_CALCULATE_BUDGET_TOOL = Tool(
    name="calculate_travel_budget",
    description=(
        "Calculates the total estimated budget for a trip by combining accommodation, "
        "flight and activity costs. Returns a breakdown by category and total per person."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "hotel_price_per_night": {
                "type": "number",
                "exclusiveMinimum": 0,
                "description": "Hotel price per night in USD",
            },
            "nights": {
                "type": "integer",
                "minimum": 1,
                "description": "Number of accommodation nights",
            },
            "flight_total_price": {
                "type": "number",
                "minimum": 0,
                "description": "Total flight price (one-way or round-trip) in USD per person",
            },
            "activities": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "price_per_person": {"type": "number", "exclusiveMinimum": 0},
                    },
                    "required": ["name", "price_per_person"],
                },
                "description": "List of activities with their price per person",
                "default": [],
            },
            "passengers": {
                "type": "integer",
                "minimum": 1,
                "description": "Number of passengers / travelers",
                "default": 1,
            },
            "currency": {
                "type": "string",
                "description": "Currency of the prices (defaults to USD)",
                "default": "USD",
            },
        },
        "required": ["hotel_price_per_night", "nights", "flight_total_price"],
    },
)

_CHECK_VISA_TOOL = Tool(
    name="check_visa_requirements",
    description=(
        "Checks whether a visa is required to travel between two countries and lists the necessary documents. "
        "Covers the main tourist corridors between Latin America and Spain."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "origin_country": {
                "type": "string",
                "description": "Traveler's country of origin (where their passport is from)",
                "minLength": 2,
            },
            "destination_country": {
                "type": "string",
                "description": "Destination country",
                "minLength": 2,
            },
        },
        "required": ["origin_country", "destination_country"],
    },
)

_GET_PACKING_LIST_TOOL = Tool(
    name="get_packing_list",
    description=(
        "Generates a personalized packing list based on destination, trip duration, "
        "climate and planned activities. Helps travelers prepare their luggage."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "destination": {
                "type": "string",
                "description": "Trip destination city or region",
                "minLength": 2,
            },
            "duration_days": {
                "type": "integer",
                "minimum": 1,
                "description": "Trip duration in days",
            },
            "climate": {
                "type": "string",
                "enum": ["warm", "mild", "cold"],
                "description": "Expected climate at the destination",
            },
            "activities": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "cultural_tour", "adventure", "gastronomy",
                        "nature", "water_sports", "wellness",
                    ],
                },
                "description": "Planned activity types. Optional.",
                "default": [],
            },
        },
        "required": ["destination", "duration_days", "climate"],
    },
)


# ─────────────────────────────────────────────────────────────────────────────
# Handlers
# ─────────────────────────────────────────────────────────────────────────────


async def _get_destination_info_handler(arguments: dict[str, Any]) -> list[TextContent]:
    destination = arguments.get("destination", "").strip().lower()
    info = _DESTINATION_INFO.get(destination)

    if not info:
        # Partial match fallback
        for key, value in _DESTINATION_INFO.items():
            if destination in key or key in destination:
                info = value
                break

    if not info:
        return [TextContent(
            type="text",
            text=json.dumps({
                "error": f"No information found for destination '{arguments.get('destination')}'",
                "available_destinations": [v["city"] for v in _DESTINATION_INFO.values()],
            }, ensure_ascii=False, indent=2),
        )]

    return [TextContent(type="text", text=json.dumps(info, ensure_ascii=False, indent=2))]


async def _convert_currency_handler(arguments: dict[str, Any]) -> list[TextContent]:
    amount = float(arguments.get("amount", 0))
    from_cur = arguments.get("from_currency", "").upper()
    to_cur = arguments.get("to_currency", "").upper()

    if from_cur not in _EXCHANGE_RATES:
        return [TextContent(type="text", text=json.dumps(
            {"error": f"Source currency '{from_cur}' not supported",
             "available_currencies": list(_EXCHANGE_RATES.keys())},
            ensure_ascii=False,
        ))]
    if to_cur not in _EXCHANGE_RATES:
        return [TextContent(type="text", text=json.dumps(
            {"error": f"Target currency '{to_cur}' not supported",
             "available_currencies": list(_EXCHANGE_RATES.keys())},
            ensure_ascii=False,
        ))]

    # Convert to USD as base, then to target currency
    amount_in_usd = amount / _EXCHANGE_RATES[from_cur]
    converted_amount = amount_in_usd * _EXCHANGE_RATES[to_cur]

    result = {
        "original_amount": amount,
        "from_currency": from_cur,
        "converted_amount": round(converted_amount, 2),
        "to_currency": to_cur,
        "rate_used": f"1 {from_cur} = {round(_EXCHANGE_RATES[to_cur] / _EXCHANGE_RATES[from_cur], 4)} {to_cur}",
        "note": "Approximate reference rates. Actual rates may vary.",
    }
    return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]


async def _calculate_budget_handler(arguments: dict[str, Any]) -> list[TextContent]:
    hotel_price_per_night = float(arguments.get("hotel_price_per_night", 0))
    nights = int(arguments.get("nights", 0))
    flight_total_price = float(arguments.get("flight_total_price", 0))
    activities = arguments.get("activities", [])
    passengers = int(arguments.get("passengers", 1))
    currency = arguments.get("currency", "USD")

    accommodation_cost = hotel_price_per_night * nights
    flight_cost = flight_total_price * passengers
    activities_cost = sum(float(a.get("price_per_person", 0)) * passengers for a in activities)
    total = accommodation_cost + flight_cost + activities_cost

    result = {
        "currency": currency,
        "passengers": passengers,
        "breakdown": {
            "accommodation": {
                "price_per_night": hotel_price_per_night,
                "nights": nights,
                "subtotal": round(accommodation_cost, 2),
            },
            "flights": {
                "price_per_person": flight_total_price,
                "subtotal_all_passengers": round(flight_cost, 2),
            },
            "activities": {
                "details": [
                    {
                        "name": a.get("name", "Activity"),
                        "price_per_person": float(a.get("price_per_person", 0)),
                        "subtotal": round(float(a.get("price_per_person", 0)) * passengers, 2),
                    }
                    for a in activities
                ],
                "subtotal": round(activities_cost, 2),
            },
        },
        "estimated_total": round(total, 2),
        "total_per_person": round(total / passengers, 2) if passengers > 0 else 0,
    }
    return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]


async def _check_visa_handler(arguments: dict[str, Any]) -> list[TextContent]:
    origin = arguments.get("origin_country", "").strip().lower()
    destination = arguments.get("destination_country", "").strip().lower()

    info = _VISA_REQUIREMENTS.get((origin, destination))
    if not info:
        return [TextContent(type="text", text=json.dumps({
            "origin_country": arguments.get("origin_country"),
            "destination_country": arguments.get("destination_country"),
            "requires_visa": None,
            "note": (
                "No specific information found for this corridor. "
                "We recommend consulting the embassy or consulate of the destination country before traveling. "
                f"Available corridors: {[f'{o} → {d}' for o, d in _VISA_REQUIREMENTS.keys()]}"
            ),
        }, ensure_ascii=False, indent=2))]

    return [TextContent(type="text", text=json.dumps({
        "origin_country": arguments.get("origin_country"),
        "destination_country": arguments.get("destination_country"),
        **info,
    }, ensure_ascii=False, indent=2))]


async def _get_packing_list_handler(arguments: dict[str, Any]) -> list[TextContent]:
    destination = arguments.get("destination", "")
    duration_days = int(arguments.get("duration_days", 1))
    climate = arguments.get("climate", "mild")
    activities = arguments.get("activities", [])

    packing_list: dict[str, list[str]] = {
        "essentials": _PACKING_ITEMS["essentials"].copy(),
        "technology": _PACKING_ITEMS["technology"].copy(),
        "clothing_and_accessories": [],
        "activity_specific_items": [],
    }

    # Add items based on climate
    climate_key = f"{climate}_weather"
    packing_list["clothing_and_accessories"] = _PACKING_ITEMS.get(climate_key, []).copy()

    # Add items based on planned activities
    activity_key_map = {
        "adventure": "adventure_activities",
        "water_sports": "water_activities",
        "cultural_tour": "cultural_activities",
        "gastronomy": "gastronomy_activities",
        "wellness": "wellness_activities",
        "nature": "adventure_activities",  # nature shares items with adventure
    }
    seen: set[str] = set()
    for activity in activities:
        key = activity_key_map.get(activity)
        if key and key not in seen:
            packing_list["activity_specific_items"].extend(_PACKING_ITEMS.get(key, []))
            seen.add(key)

    # Luggage suggestion based on duration
    if duration_days <= 3:
        suggested_luggage = "Carry-on bag (up to 10 kg)"
    elif duration_days <= 7:
        suggested_luggage = "Medium suitcase (up to 23 kg)"
    else:
        suggested_luggage = "Large suitcase (up to 32 kg)"

    result = {
        "destination": destination,
        "duration_days": duration_days,
        "climate": climate,
        "suggested_luggage_type": suggested_luggage,
        "packing_list": packing_list,
        "note": "Suggested list. Adjust based on your travel style and airline baggage policies.",
    }
    return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]


# ─────────────────────────────────────────────────────────────────────────────
# Registration
# ─────────────────────────────────────────────────────────────────────────────


def register_info_tools(registry: ToolRegistry) -> None:
    """
    Register the 5 information and utility tools in the registry.

    These tools require no repository or external use case.
    They are pure functions or static lookups.

    Args:
        registry: Centralized tool registry.
    """
    registry.register(_GET_DESTINATION_INFO_TOOL, _get_destination_info_handler)
    registry.register(_CONVERT_CURRENCY_TOOL, _convert_currency_handler)
    registry.register(_CALCULATE_BUDGET_TOOL, _calculate_budget_handler)
    registry.register(_CHECK_VISA_TOOL, _check_visa_handler)
    registry.register(_GET_PACKING_LIST_TOOL, _get_packing_list_handler)
    logger.info(
        "Info tools registered: get_destination_info, convert_currency, "
        "calculate_travel_budget, check_visa_requirements, get_packing_list"
    )
