"""
Infrastructure Layer – Herramientas MCP de información y utilidad.

Registra 5 herramientas estáticas que no requieren repositorio:
  - obtener_info_destino:       Información general de un destino.
  - convertir_moneda:           Conversión entre monedas.
  - calcular_presupuesto_viaje: Cálculo del presupuesto total estimado.
  - verificar_requisitos_visa:  Requisitos de visa entre dos países.
  - lista_equipaje_viaje:       Lista de equipaje según destino y actividades.

Principios aplicados:
  - SRP: cada herramienta tiene un único propósito bien definido.
  - OCP: agregar una nueva herramienta es añadir una función y llamar a registry.register().
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.types import TextContent, Tool

from hotel_mcp_server.infrastructure.mcp.registry import ToolRegistry

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Datos estáticos de referencia
# ─────────────────────────────────────────────────────────────────────────────

_INFO_DESTINOS: dict[str, dict] = {
    "cancún": {
        "ciudad": "Cancún", "pais": "México",
        "descripcion": "Ciudad costera en el Caribe mexicano, famosa por sus playas de arena blanca, el arrecife mesoamericano y la zona hotelera de clase mundial.",
        "clima": "Tropical húmedo. Temp. media 27°C. Temporada de huracanes: junio-noviembre.",
        "moneda_local": "Peso Mexicano (MXN)", "tasa_usd_aproximada": "1 USD ≈ 17 MXN",
        "zona_horaria": "UTC-5 (CST)",
        "mejor_epoca": "Diciembre a abril (temporada seca y fresca)",
        "idioma_oficial": "Español",
        "atracciones_destacadas": ["Zona Hotelera", "Chichén Itzá", "Isla Mujeres", "Arrecife Mesoamericano", "Cenotes"],
    },
    "madrid": {
        "ciudad": "Madrid", "pais": "España",
        "descripcion": "Capital de España y centro cultural de Europa. Ofrece museos de primer nivel, gastronomía excepcional, vida nocturna vibrante y arquitectura histórica.",
        "clima": "Mediterráneo continental. Veranos calurosos (35°C+), inviernos fríos (5°C).",
        "moneda_local": "Euro (EUR)", "tasa_usd_aproximada": "1 USD ≈ 0.92 EUR",
        "zona_horaria": "UTC+1 (CET) / UTC+2 (CEST en verano)",
        "mejor_epoca": "Marzo-mayo y septiembre-octubre (clima templado)",
        "idioma_oficial": "Español",
        "atracciones_destacadas": ["Museo del Prado", "Parque del Retiro", "Palacio Real", "Mercado de San Miguel", "Gran Vía"],
    },
    "buenos aires": {
        "ciudad": "Buenos Aires", "pais": "Argentina",
        "descripcion": "La París de Sudamérica. Mezcla única de cultura europea y latinoamericana, famosa por el tango, la gastronomía, la arquitectura y su vida cultural intensa.",
        "clima": "Templado. Veranos (dic-feb) cálidos 30°C, inviernos (jun-ago) frescos 10°C.",
        "moneda_local": "Peso Argentino (ARS)", "tasa_usd_aproximada": "Variable — consultar tasa oficial y blue",
        "zona_horaria": "UTC-3 (ART)",
        "mejor_epoca": "Septiembre-noviembre y marzo-mayo (primavera/otoño suaves)",
        "idioma_oficial": "Español",
        "atracciones_destacadas": ["La Boca", "San Telmo", "Recoleta", "Teatro Colón", "Puerto Madero"],
    },
    "bogotá": {
        "ciudad": "Bogotá", "pais": "Colombia",
        "descripcion": "Capital de Colombia ubicada a 2.600 m de altitud. Centro histórico colonial, museos de oro únicos en el mundo y una escena gastronómica emergente.",
        "clima": "Andino fresco. Temp. media 14°C todo el año. Lluvias: marzo-mayo y oct-nov.",
        "moneda_local": "Peso Colombiano (COP)", "tasa_usd_aproximada": "1 USD ≈ 4.000 COP",
        "zona_horaria": "UTC-5 (COT)",
        "mejor_epoca": "Diciembre-febrero y julio-agosto (temporada seca)",
        "idioma_oficial": "Español",
        "atracciones_destacadas": ["La Candelaria", "Museo del Oro", "Monserrate", "Usaquén", "Zona Rosa"],
    },
    "lima": {
        "ciudad": "Lima", "pais": "Perú",
        "descripcion": "Capital gastronómica de América Latina. Puerta de entrada a Machu Picchu, con arqueología precolombina, cocina de clase mundial y distritos coloniales.",
        "clima": "Desértico costero. Gris y húmedo (jun-nov), soleado en verano (dic-may). Temp. 15-25°C.",
        "moneda_local": "Sol Peruano (PEN)", "tasa_usd_aproximada": "1 USD ≈ 3.75 PEN",
        "zona_horaria": "UTC-5 (PET)",
        "mejor_epoca": "Diciembre-abril (verano soleado)",
        "idioma_oficial": "Español",
        "atracciones_destacadas": ["Miraflores", "Barranco", "Larco Mar", "Huaca Pucllana", "Circuito Mágico del Agua"],
    },
    "cuenca": {
        "ciudad": "Cuenca", "pais": "Ecuador",
        "descripcion": "Ciudad Patrimonio de la Humanidad en los Andes ecuatorianos. Conocida por su arquitectura colonial, artesanía en paja toquilla y paisajes andinos impresionantes.",
        "clima": "Andino templado. Temp. media 15°C. Lluvias: febrero-mayo.",
        "moneda_local": "Dólar Estadounidense (USD)",
        "zona_horaria": "UTC-5 (ECT)",
        "mejor_epoca": "Junio-agosto (verano andino seco y soleado)",
        "idioma_oficial": "Español",
        "atracciones_destacadas": ["Centro Histórico", "Parque Cajas", "Mercado 10 de Agosto", "Ingapirca", "Museo Pumapungo"],
    },
}

_TASAS_CAMBIO: dict[str, float] = {
    # Tasas aproximadas respecto a USD (1 USD = X moneda)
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

_REQUISITOS_VISA: dict[tuple[str, str], dict] = {
    # Formato: (pais_origen, pais_destino) → info
    ("colombia", "españa"): {
        "requiere_visa": False,
        "tipo_visa": "No requerida",
        "duracion_maxima_dias": 90,
        "documentos_requeridos": ["Pasaporte vigente", "Seguro de viaje", "Comprobante de hospedaje", "Fondos suficientes"],
        "nota": "Ciudadanos colombianos pueden ingresar a España sin visa por 90 días dentro de un período de 180 días.",
    },
    ("argentina", "españa"): {
        "requiere_visa": False,
        "tipo_visa": "No requerida",
        "duracion_maxima_dias": 90,
        "documentos_requeridos": ["Pasaporte vigente o DNI argentino", "Seguro de viaje recomendado"],
        "nota": "Acceso libre a España y toda la zona Schengen por 90 días.",
    },
    ("mexico", "españa"): {
        "requiere_visa": False,
        "tipo_visa": "No requerida",
        "duracion_maxima_dias": 90,
        "documentos_requeridos": ["Pasaporte vigente", "Comprobante de regreso", "Hospedaje reservado"],
        "nota": "México tiene acuerdo de libre circulación con España.",
    },
    ("peru", "españa"): {
        "requiere_visa": False,
        "tipo_visa": "No requerida",
        "duracion_maxima_dias": 90,
        "documentos_requeridos": ["Pasaporte vigente", "Seguro médico de viaje", "Reserva de hotel"],
        "nota": "Peruanos pueden ingresar a España sin visa por hasta 90 días.",
    },
    ("colombia", "mexico"): {
        "requiere_visa": False,
        "tipo_visa": "No requerida",
        "duracion_maxima_dias": 180,
        "documentos_requeridos": ["Pasaporte vigente", "Comprobante de regreso"],
        "nota": "Colombia y México tienen acuerdo de libre tránsito.",
    },
    ("argentina", "peru"): {
        "requiere_visa": False,
        "tipo_visa": "No requerida",
        "duracion_maxima_dias": 90,
        "documentos_requeridos": ["Pasaporte o DNI argentino vigente"],
        "nota": "Acceso libre por acuerdos del MERCOSUR y Comunidad Andina.",
    },
}

_ITEMS_EQUIPAJE: dict[str, list[str]] = {
    "esenciales": [
        "Pasaporte / documento de identidad vigente",
        "Seguro de viaje con cobertura médica",
        "Tarjetas de crédito/débito internacionales",
        "Efectivo en moneda local",
        "Cargadores y adaptadores de enchufe",
        "Medicamentos personales y botiquín básico",
        "Copia digital y física de documentos importantes",
    ],
    "tecnologia": [
        "Smartphone desbloqueado (SIM local o eSIM)",
        "Power bank",
        "Auriculares",
        "Cámara fotográfica o mejora del smartphone",
    ],
    "clima_calido": [
        "Ropa ligera de secado rápido",
        "Ropa de baño y pareo",
        "Protector solar SPF 50+",
        "Repelente de insectos",
        "Gafas de sol polarizadas",
        "Sombrero o gorra",
        "Sandalias cómodas",
    ],
    "clima_templado": [
        "Capas de ropa (camisetas + suéter + chaqueta ligera)",
        "Pantalones versátiles",
        "Zapatos cómodos para caminar",
        "Impermeable compacto",
    ],
    "clima_frio": [
        "Abrigo grueso",
        "Capas térmicas (base + intermedia + exterior)",
        "Guantes y bufanda",
        "Botas impermeables",
        "Gorro de lana",
    ],
    "actividades_aventura": [
        "Botas de trekking con buen agarre",
        "Mochila de día (20-30L)",
        "Bastones de trekking (plegables)",
        "Ropa térmica de compresión",
        "Botella de agua reutilizable con filtro",
        "Linterna frontal con pilas extra",
        "Snacks energéticos",
    ],
    "actividades_acuaticas": [
        "Traje de baño extra",
        "Toalla de microfibra",
        "Zapatos de agua",
        "Bolsa impermeable",
        "Crema solar resistente al agua",
    ],
    "actividades_culturales": [
        "Ropa respetuosa (hombros y rodillas cubiertos para templos/iglesias)",
        "Cuaderno de notas",
        "Guía de viaje o app offline",
    ],
    "actividades_gastronomia": [
        "Antiácidos y probióticos preventivos",
        "Lista de alergias alimentarias en el idioma local",
    ],
    "actividades_bienestar": [
        "Ropa de yoga o fitness",
        "Esterilla compacta de viaje",
        "Aceites esenciales personales",
    ],
}


# ─────────────────────────────────────────────────────────────────────────────
# Definiciones de herramientas
# ─────────────────────────────────────────────────────────────────────────────

_INFO_DESTINO_TOOL = Tool(
    name="obtener_info_destino",
    description=(
        "Proporciona información general sobre un destino turístico: descripción, clima, "
        "moneda local, zona horaria, mejor época para visitar e idioma oficial. "
        "Útil para contextualizar búsquedas de hoteles, vuelos y actividades."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "destino": {
                "type": "string",
                "description": "Nombre de la ciudad o destino (ej: 'Cancún', 'Madrid', 'Buenos Aires')",
                "minLength": 2,
            }
        },
        "required": ["destino"],
    },
)

_CONVERTIR_MONEDA_TOOL = Tool(
    name="convertir_moneda",
    description=(
        "Convierte un monto entre dos monedas usando tasas de cambio aproximadas. "
        "Monedas soportadas: USD, EUR, MXN, ARS, COP, PEN, BRL, CLP, UYU, GBP, CAD, JPY."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "monto": {
                "type": "number",
                "exclusiveMinimum": 0,
                "description": "Cantidad a convertir",
            },
            "moneda_origen": {
                "type": "string",
                "description": "Código ISO 4217 de la moneda de origen (ej: 'USD', 'EUR', 'MXN')",
                "minLength": 3,
                "maxLength": 3,
            },
            "moneda_destino": {
                "type": "string",
                "description": "Código ISO 4217 de la moneda destino (ej: 'COP', 'ARS', 'PEN')",
                "minLength": 3,
                "maxLength": 3,
            },
        },
        "required": ["monto", "moneda_origen", "moneda_destino"],
    },
)

_CALCULAR_PRESUPUESTO_TOOL = Tool(
    name="calcular_presupuesto_viaje",
    description=(
        "Calcula el presupuesto total estimado de un viaje combinando el costo de alojamiento, "
        "vuelos y actividades. Devuelve un desglose por categoría y el total por persona."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "precio_hotel_noche": {
                "type": "number",
                "exclusiveMinimum": 0,
                "description": "Precio por noche de hotel en USD",
            },
            "noches": {
                "type": "integer",
                "minimum": 1,
                "description": "Número de noches de alojamiento",
            },
            "precio_vuelo_total": {
                "type": "number",
                "minimum": 0,
                "description": "Precio total del vuelo (ida o ida y vuelta) en USD por persona",
            },
            "actividades": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "nombre": {"type": "string"},
                        "precio_por_persona": {"type": "number", "exclusiveMinimum": 0},
                    },
                    "required": ["nombre", "precio_por_persona"],
                },
                "description": "Lista de actividades con su precio por persona",
                "default": [],
            },
            "pasajeros": {
                "type": "integer",
                "minimum": 1,
                "description": "Número de pasajeros/viajeros",
                "default": 1,
            },
            "moneda": {
                "type": "string",
                "description": "Moneda de los precios (por defecto USD)",
                "default": "USD",
            },
        },
        "required": ["precio_hotel_noche", "noches", "precio_vuelo_total"],
    },
)

_VISA_TOOL = Tool(
    name="verificar_requisitos_visa",
    description=(
        "Verifica si se requiere visa para viajar entre dos países e indica los documentos necesarios. "
        "Cubre los principales corredores turísticos de América Latina y España."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "pais_origen": {
                "type": "string",
                "description": "País de origen del viajero (donde tiene el pasaporte)",
                "minLength": 2,
            },
            "pais_destino": {
                "type": "string",
                "description": "País de destino del viaje",
                "minLength": 2,
            },
        },
        "required": ["pais_origen", "pais_destino"],
    },
)

_EQUIPAJE_TOOL = Tool(
    name="lista_equipaje_viaje",
    description=(
        "Genera una lista de equipaje personalizada según el destino, duración del viaje, "
        "clima y tipo de actividades planificadas. Ayuda al viajero a preparar su maleta."
    ),
    inputSchema={
        "type": "object",
        "properties": {
            "destino": {
                "type": "string",
                "description": "Ciudad o destino del viaje",
                "minLength": 2,
            },
            "duracion_dias": {
                "type": "integer",
                "minimum": 1,
                "description": "Duración del viaje en días",
            },
            "clima": {
                "type": "string",
                "enum": ["calido", "templado", "frio"],
                "description": "Clima esperado en el destino",
            },
            "actividades": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "tour_cultural", "aventura", "gastronomia",
                        "naturaleza", "deporte_acuatico", "bienestar",
                    ],
                },
                "description": "Tipos de actividades planificadas. Opcional.",
                "default": [],
            },
        },
        "required": ["destino", "duracion_dias", "clima"],
    },
)


# ─────────────────────────────────────────────────────────────────────────────
# Handlers
# ─────────────────────────────────────────────────────────────────────────────


async def _info_destino_handler(arguments: dict[str, Any]) -> list[TextContent]:
    destino = arguments.get("destino", "").strip().lower()
    info = _INFO_DESTINOS.get(destino)

    if not info:
        # Búsqueda parcial
        for key, value in _INFO_DESTINOS.items():
            if destino in key or key in destino:
                info = value
                break

    if not info:
        return [TextContent(
            type="text",
            text=json.dumps({
                "error": f"No se encontró información para el destino '{arguments.get('destino')}'",
                "destinos_disponibles": [v["ciudad"] for v in _INFO_DESTINOS.values()],
            }, ensure_ascii=False, indent=2),
        )]

    return [TextContent(type="text", text=json.dumps(info, ensure_ascii=False, indent=2))]


async def _convertir_moneda_handler(arguments: dict[str, Any]) -> list[TextContent]:
    monto = float(arguments.get("monto", 0))
    origen = arguments.get("moneda_origen", "").upper()
    destino = arguments.get("moneda_destino", "").upper()

    if origen not in _TASAS_CAMBIO:
        return [TextContent(type="text", text=json.dumps(
            {"error": f"Moneda de origen '{origen}' no soportada",
             "monedas_disponibles": list(_TASAS_CAMBIO.keys())},
            ensure_ascii=False,
        ))]
    if destino not in _TASAS_CAMBIO:
        return [TextContent(type="text", text=json.dumps(
            {"error": f"Moneda destino '{destino}' no soportada",
             "monedas_disponibles": list(_TASAS_CAMBIO.keys())},
            ensure_ascii=False,
        ))]

    # Convertir a USD como base, luego a destino
    monto_en_usd = monto / _TASAS_CAMBIO[origen]
    monto_destino = monto_en_usd * _TASAS_CAMBIO[destino]

    resultado = {
        "monto_original": monto,
        "moneda_origen": origen,
        "monto_convertido": round(monto_destino, 2),
        "moneda_destino": destino,
        "tasa_usada": f"1 {origen} = {round(_TASAS_CAMBIO[destino] / _TASAS_CAMBIO[origen], 4)} {destino}",
        "nota": "Tasas aproximadas de referencia. Las tasas reales pueden variar.",
    }
    return [TextContent(type="text", text=json.dumps(resultado, ensure_ascii=False, indent=2))]


async def _calcular_presupuesto_handler(arguments: dict[str, Any]) -> list[TextContent]:
    precio_hotel_noche = float(arguments.get("precio_hotel_noche", 0))
    noches = int(arguments.get("noches", 0))
    precio_vuelo_total = float(arguments.get("precio_vuelo_total", 0))
    actividades = arguments.get("actividades", [])
    pasajeros = int(arguments.get("pasajeros", 1))
    moneda = arguments.get("moneda", "USD")

    costo_alojamiento = precio_hotel_noche * noches
    costo_vuelos = precio_vuelo_total * pasajeros
    costo_actividades = sum(float(a.get("precio_por_persona", 0)) * pasajeros for a in actividades)
    total = costo_alojamiento + costo_vuelos + costo_actividades

    resultado = {
        "moneda": moneda,
        "pasajeros": pasajeros,
        "desglose": {
            "alojamiento": {
                "precio_noche": precio_hotel_noche,
                "noches": noches,
                "subtotal": round(costo_alojamiento, 2),
            },
            "vuelos": {
                "precio_por_persona": precio_vuelo_total,
                "subtotal_todos_pasajeros": round(costo_vuelos, 2),
            },
            "actividades": {
                "detalle": [
                    {
                        "nombre": a.get("nombre", "Actividad"),
                        "precio_por_persona": float(a.get("precio_por_persona", 0)),
                        "subtotal": round(float(a.get("precio_por_persona", 0)) * pasajeros, 2),
                    }
                    for a in actividades
                ],
                "subtotal": round(costo_actividades, 2),
            },
        },
        "total_estimado": round(total, 2),
        "total_por_persona": round(total / pasajeros, 2) if pasajeros > 0 else 0,
    }
    return [TextContent(type="text", text=json.dumps(resultado, ensure_ascii=False, indent=2))]


async def _visa_handler(arguments: dict[str, Any]) -> list[TextContent]:
    origen = arguments.get("pais_origen", "").strip().lower()
    destino = arguments.get("pais_destino", "").strip().lower()

    info = _REQUISITOS_VISA.get((origen, destino))
    if not info:
        return [TextContent(type="text", text=json.dumps({
            "pais_origen": arguments.get("pais_origen"),
            "pais_destino": arguments.get("pais_destino"),
            "requiere_visa": None,
            "nota": (
                "No se encontró información específica para este corredor. "
                "Se recomienda consultar la embajada o consulado del país destino antes de viajar. "
                f"Corredores disponibles: {[f'{o} → {d}' for o, d in _REQUISITOS_VISA.keys()]}"
            ),
        }, ensure_ascii=False, indent=2))]

    return [TextContent(type="text", text=json.dumps({
        "pais_origen": arguments.get("pais_origen"),
        "pais_destino": arguments.get("pais_destino"),
        **info,
    }, ensure_ascii=False, indent=2))]


async def _equipaje_handler(arguments: dict[str, Any]) -> list[TextContent]:
    destino = arguments.get("destino", "")
    duracion_dias = int(arguments.get("duracion_dias", 1))
    clima = arguments.get("clima", "templado")
    actividades = arguments.get("actividades", [])

    lista: dict[str, list[str]] = {
        "esenciales": _ITEMS_EQUIPAJE["esenciales"].copy(),
        "tecnologia": _ITEMS_EQUIPAJE["tecnologia"].copy(),
        "ropa_y_accesorios": [],
        "especificos_actividades": [],
    }

    # Agregar items según clima
    clave_clima = f"clima_{clima}"
    lista["ropa_y_accesorios"] = _ITEMS_EQUIPAJE.get(clave_clima, []).copy()

    # Agregar items según actividades
    mapa_actividades = {
        "aventura": "actividades_aventura",
        "deporte_acuatico": "actividades_acuaticas",
        "tour_cultural": "actividades_culturales",
        "gastronomia": "actividades_gastronomia",
        "bienestar": "actividades_bienestar",
        "naturaleza": "actividades_aventura",  # naturaleza comparte con aventura
    }
    vistos: set[str] = set()
    for actividad in actividades:
        clave = mapa_actividades.get(actividad)
        if clave and clave not in vistos:
            lista["especificos_actividades"].extend(_ITEMS_EQUIPAJE.get(clave, []))
            vistos.add(clave)

    # Sugerencia de maleta según duración
    if duracion_dias <= 3:
        tipo_maleta = "Maleta de mano (hasta 10 kg)"
    elif duracion_dias <= 7:
        tipo_maleta = "Maleta mediana (hasta 23 kg)"
    else:
        tipo_maleta = "Maleta grande (hasta 32 kg)"

    resultado = {
        "destino": destino,
        "duracion_dias": duracion_dias,
        "clima": clima,
        "tipo_maleta_sugerido": tipo_maleta,
        "lista_equipaje": lista,
        "nota": "Lista orientativa. Ajusta según tu estilo de viaje y las políticas de equipaje de tu aerolínea.",
    }
    return [TextContent(type="text", text=json.dumps(resultado, ensure_ascii=False, indent=2))]


# ─────────────────────────────────────────────────────────────────────────────
# Registro
# ─────────────────────────────────────────────────────────────────────────────


def register_info_tools(registry: ToolRegistry) -> None:
    """
    Registra las 5 herramientas de información y utilidad en el registry.

    Estas herramientas no requieren repositorio ni caso de uso externo.
    Son funciones puras o lookups estáticos.

    Args:
        registry: Registro centralizado de herramientas.
    """
    registry.register(_INFO_DESTINO_TOOL, _info_destino_handler)
    registry.register(_CONVERTIR_MONEDA_TOOL, _convertir_moneda_handler)
    registry.register(_CALCULAR_PRESUPUESTO_TOOL, _calcular_presupuesto_handler)
    registry.register(_VISA_TOOL, _visa_handler)
    registry.register(_EQUIPAJE_TOOL, _equipaje_handler)
    logger.info(
        "Herramientas de info registradas: obtener_info_destino, convertir_moneda, "
        "calcular_presupuesto_viaje, verificar_requisitos_visa, lista_equipaje_viaje"
    )
