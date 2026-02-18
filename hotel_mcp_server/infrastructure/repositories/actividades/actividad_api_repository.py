"""
Infrastructure Layer – Implementación mock del repositorio de actividades.

Adaptador in-memory que implementa el puerto ActividadRepository.
Incluye 10 actividades de demostración en ciudades latinoamericanas y españolas.
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import date
from typing import Optional

from hotel_mcp_server.domain.actividades.entities import (
    Actividad,
    CategoriaActividad,
    DisponibilidadActividad,
    NivelDificultad,
)
from hotel_mcp_server.domain.actividades.repositories import (
    ActividadRepository,
    ActividadRepositoryError,
)

logger = logging.getLogger(__name__)


def _normalizar(texto: str) -> str:
    """Normaliza texto para búsqueda: minúsculas y sin tildes."""
    import unicodedata
    return unicodedata.normalize("NFD", texto.lower()).encode("ascii", "ignore").decode("ascii")


# ─── Datos de demostración ───────────────────────────────────────────────────

_MOCK_ACTIVIDADES: list[dict] = [
    {
        "nombre": "Tour Histórico por el Casco Viejo",
        "descripcion": "Recorrido a pie por calles coloniales, plazas y catedrales con guía experto en historia latinoamericana.",
        "ciudad": "Bogotá", "pais": "Colombia",
        "categoria": CategoriaActividad.TOUR_CULTURAL,
        "duracion_horas": 3.0, "nivel_dificultad": NivelDificultad.BAJA,
        "idiomas": ["español", "inglés"], "min_participantes": 1, "max_participantes": 15,
        "precio_base": (25.0, 45.0),
        "incluye": ["guía profesional", "auriculares", "mapa de la ciudad"],
        "punto_encuentro": "Plaza de Bolívar, frente a la Catedral Primada",
    },
    {
        "nombre": "Snorkel en el Arrecife Mesoamericano",
        "descripcion": "Exploración del segundo arrecife de coral más grande del mundo con equipo completo y instructor certificado.",
        "ciudad": "Cancún", "pais": "México",
        "categoria": CategoriaActividad.DEPORTE_ACUATICO,
        "duracion_horas": 4.0, "nivel_dificultad": NivelDificultad.MEDIA,
        "idiomas": ["español", "inglés"], "min_participantes": 2, "max_participantes": 12,
        "precio_base": (55.0, 85.0),
        "incluye": ["equipo de snorkel", "chaleco salvavidas", "instructor certificado", "transporte acuático"],
        "punto_encuentro": "Marina El Embarcadero, Boulevard Kukulcán Km 4",
    },
    {
        "nombre": "Cata de Vinos en Bodega Mendocina",
        "descripcion": "Visita guiada a viñedo con degustación de 5 varietales y maridaje con quesos y embutidos regionales.",
        "ciudad": "Buenos Aires", "pais": "Argentina",
        "categoria": CategoriaActividad.GASTRONOMIA,
        "duracion_horas": 2.5, "nivel_dificultad": NivelDificultad.BAJA,
        "idiomas": ["español"], "min_participantes": 1, "max_participantes": 20,
        "precio_base": (35.0, 60.0),
        "incluye": ["5 vinos de degustación", "tabla de quesos y embutidos", "transporte desde el centro"],
        "punto_encuentro": "Hotel Alvear Palace, recepción principal",
    },
    {
        "nombre": "Trekking al Volcán Cotopaxi",
        "descripcion": "Ascenso guiado al refugio del volcán activo más alto del mundo con vistas panorámicas de los Andes.",
        "ciudad": "Cuenca", "pais": "Ecuador",
        "categoria": CategoriaActividad.AVENTURA,
        "duracion_horas": 8.0, "nivel_dificultad": NivelDificultad.ALTA,
        "idiomas": ["español", "inglés"], "min_participantes": 2, "max_participantes": 8,
        "precio_base": (80.0, 130.0),
        "incluye": ["guía de montaña certificado", "equipo de seguridad completo", "almuerzo de campo", "transporte desde Cuenca"],
        "punto_encuentro": "Hotel Crespo, Calle Larga, Cuenca (07:00 AM)",
    },
    {
        "nombre": "Visita Guiada a Machu Picchu",
        "descripcion": "Tour de día completo a la ciudadela inca patrimonio de la humanidad con tren panorámico y guía arqueológico.",
        "ciudad": "Lima", "pais": "Perú",
        "categoria": CategoriaActividad.TOUR_CULTURAL,
        "duracion_horas": 12.0, "nivel_dificultad": NivelDificultad.MEDIA,
        "idiomas": ["español", "inglés", "francés"], "min_participantes": 1, "max_participantes": 16,
        "precio_base": (120.0, 200.0),
        "incluye": ["tren panorámico ida y vuelta", "entrada a Machu Picchu", "guía arqueológico certificado", "almuerzo buffet"],
        "punto_encuentro": "Hotel JW Marriott Lima, lobby (04:30 AM)",
    },
    {
        "nombre": "Tour Gastronómico por el Mercado de San Miguel",
        "descripcion": "Degustación guiada de tapas, jamón ibérico, quesos y vinos en el mercado más emblemático de Madrid.",
        "ciudad": "Madrid", "pais": "España",
        "categoria": CategoriaActividad.GASTRONOMIA,
        "duracion_horas": 2.0, "nivel_dificultad": NivelDificultad.BAJA,
        "idiomas": ["español", "inglés"], "min_participantes": 1, "max_participantes": 10,
        "precio_base": (50.0, 80.0),
        "incluye": ["10 degustaciones incluidas", "copa de vino o cava", "guía gastronómico experto"],
        "punto_encuentro": "Puerta principal del Mercado de San Miguel",
    },
    {
        "nombre": "Rafting en el Río Usumacinta",
        "descripcion": "Descenso en balsa por uno de los ríos más caudalosos de México con rápidos clase III entre selva tropical.",
        "ciudad": "Cancún", "pais": "México",
        "categoria": CategoriaActividad.AVENTURA,
        "duracion_horas": 5.0, "nivel_dificultad": NivelDificultad.MEDIA,
        "idiomas": ["español"], "min_participantes": 4, "max_participantes": 10,
        "precio_base": (65.0, 95.0),
        "incluye": ["equipo de rafting completo", "casco y chaleco salvavidas", "instructor certificado", "snack energético y agua"],
        "punto_encuentro": "Embarcadero Selva Maya (transporte incluido desde Cancún)",
    },
    {
        "nombre": "Sesión de Yoga al Amanecer en la Reserva Natural",
        "descripcion": "Práctica de yoga hatha al aire libre al amanecer con vista a la cordillera andina, incluye desayuno saludable.",
        "ciudad": "Bogotá", "pais": "Colombia",
        "categoria": CategoriaActividad.BIENESTAR,
        "duracion_horas": 2.0, "nivel_dificultad": NivelDificultad.BAJA,
        "idiomas": ["español", "inglés"], "min_participantes": 1, "max_participantes": 20,
        "precio_base": (20.0, 40.0),
        "incluye": ["esterilla de yoga", "instructor certificado", "desayuno saludable", "infusiones andinas"],
        "punto_encuentro": "Parque Natural Chicaque, entrada principal (06:00 AM)",
    },
    {
        "nombre": "Avistamiento de Aves en los Humedales de Pachacámac",
        "descripcion": "Excursión matutina en bote por humedales costeros con más de 200 especies de aves registradas y guía ornitólogo.",
        "ciudad": "Lima", "pais": "Perú",
        "categoria": CategoriaActividad.NATURALEZA,
        "duracion_horas": 6.0, "nivel_dificultad": NivelDificultad.BAJA,
        "idiomas": ["español", "inglés"], "min_participantes": 2, "max_participantes": 8,
        "precio_base": (45.0, 75.0),
        "incluye": ["bote de bajo impacto", "guía ornitólogo certificado", "binoculares profesionales", "desayuno campestre"],
        "punto_encuentro": "Embarcadero Pachacámac (transporte desde Lima incluido)",
    },
    {
        "nombre": "Clase de Tango y Cena Show en San Telmo",
        "descripcion": "Clase interactiva de tango de 90 minutos con bailarines profesionales seguida de cena de 3 pasos y espectáculo.",
        "ciudad": "Buenos Aires", "pais": "Argentina",
        "categoria": CategoriaActividad.TOUR_CULTURAL,
        "duracion_horas": 4.0, "nivel_dificultad": NivelDificultad.BAJA,
        "idiomas": ["español", "inglés"], "min_participantes": 1, "max_participantes": 20,
        "precio_base": (75.0, 110.0),
        "incluye": ["clase de tango 90 minutos", "cena de 3 pasos con maridaje", "espectáculo de tango profesional", "copa de vino Malbec"],
        "punto_encuentro": "La Catedral del Tango, Sarmiento 4006, San Telmo (19:30)",
    },
]


# ─── Repositorio Mock ────────────────────────────────────────────────────────


class MockActividadRepository(ActividadRepository):
    """
    Implementación in-memory del repositorio de actividades.

    Filtra las actividades mock por destino, categoría y precio máximo.
    Genera plazas disponibles aleatoria para cada consulta.
    """

    async def buscar_actividades(
        self,
        destino: str,
        fecha: date,
        categoria: Optional[CategoriaActividad] = None,
        max_precio_por_persona: Optional[float] = None,
    ) -> list[DisponibilidadActividad]:
        logger.info("MockActividadRepository: buscando actividades en '%s'", destino)

        resultados: list[DisponibilidadActividad] = []

        for data in _MOCK_ACTIVIDADES:
            # Filtrar por destino (ciudad o país, sin tildes, case-insensitive, parcial)
            destino_norm = _normalizar(destino)
            if (
                destino_norm not in _normalizar(data["ciudad"])
                and destino_norm not in _normalizar(data["pais"])
            ):
                continue

            # Filtrar por categoría
            if categoria is not None and data["categoria"] != categoria:
                continue

            # Generar precio aleatorio dentro del rango base
            precio_min, precio_max = data["precio_base"]
            precio = round(random.uniform(precio_min, precio_max), 2)

            # Filtrar por precio máximo
            if max_precio_por_persona is not None and precio > max_precio_por_persona:
                continue

            actividad = Actividad(
                id=str(uuid.uuid4()),
                nombre=data["nombre"],
                descripcion=data["descripcion"],
                ciudad=data["ciudad"],
                pais=data["pais"],
                categoria=data["categoria"],
                duracion_horas=data["duracion_horas"],
                nivel_dificultad=data["nivel_dificultad"],
                idiomas=data["idiomas"],
                min_participantes=data["min_participantes"],
                max_participantes=data["max_participantes"],
            )

            plazas = random.randint(data["min_participantes"], data["max_participantes"])

            resultados.append(
                DisponibilidadActividad(
                    actividad=actividad,
                    fecha=fecha,
                    plazas_disponibles=plazas,
                    precio_por_persona=precio,
                    moneda="USD",
                    incluye=data["incluye"],
                    punto_encuentro=data["punto_encuentro"],
                )
            )

        return resultados
