"""
Infrastructure Layer – Mock activity repository implementation.

In-memory adapter implementing the ActivityRepository port.
Includes 10 demo activities across Latin American and Spanish cities.
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import date
from typing import Optional

from travel_mcp.domain.activities.entities import (
    Activity,
    ActivityAvailability,
    ActivityCategory,
    DifficultyLevel,
)
from travel_mcp.domain.activities.repositories import (
    ActivityRepository,
    ActivityRepositoryError,
)

logger = logging.getLogger(__name__)


def _normalize(text: str) -> str:
    """Normalize text for search: lowercase and strip accents."""
    import unicodedata
    return unicodedata.normalize("NFD", text.lower()).encode("ascii", "ignore").decode("ascii")


# ─── Demo data ───────────────────────────────────────────────────────────────

_MOCK_ACTIVITIES: list[dict] = [
    {
        "name": "Tour Histórico por el Casco Viejo",
        "description": "Recorrido a pie por calles coloniales, plazas y catedrales con guía experto en historia latinoamericana.",
        "city": "Bogotá", "country": "Colombia",
        "category": ActivityCategory.CULTURAL_TOUR,
        "duration_hours": 3.0, "difficulty": DifficultyLevel.LOW,
        "languages": ["español", "inglés"], "min_participants": 1, "max_participants": 15,
        "base_price": (25.0, 45.0),
        "includes": ["guía profesional", "auriculares", "mapa de la ciudad"],
        "meeting_point": "Plaza de Bolívar, frente a la Catedral Primada",
    },
    {
        "name": "Snorkel en el Arrecife Mesoamericano",
        "description": "Exploración del segundo arrecife de coral más grande del mundo con equipo completo y instructor certificado.",
        "city": "Cancún", "country": "México",
        "category": ActivityCategory.WATER_SPORTS,
        "duration_hours": 4.0, "difficulty": DifficultyLevel.MEDIUM,
        "languages": ["español", "inglés"], "min_participants": 2, "max_participants": 12,
        "base_price": (55.0, 85.0),
        "includes": ["equipo de snorkel", "chaleco salvavidas", "instructor certificado", "transporte acuático"],
        "meeting_point": "Marina El Embarcadero, Boulevard Kukulcán Km 4",
    },
    {
        "name": "Cata de Vinos en Bodega Mendocina",
        "description": "Visita guiada a viñedo con degustación de 5 varietales y maridaje con quesos y embutidos regionales.",
        "city": "Buenos Aires", "country": "Argentina",
        "category": ActivityCategory.GASTRONOMY,
        "duration_hours": 2.5, "difficulty": DifficultyLevel.LOW,
        "languages": ["español"], "min_participants": 1, "max_participants": 20,
        "base_price": (35.0, 60.0),
        "includes": ["5 vinos de degustación", "tabla de quesos y embutidos", "transporte desde el centro"],
        "meeting_point": "Hotel Alvear Palace, recepción principal",
    },
    {
        "name": "Trekking al Volcán Cotopaxi",
        "description": "Ascenso guiado al refugio del volcán activo más alto del mundo con vistas panorámicas de los Andes.",
        "city": "Cuenca", "country": "Ecuador",
        "category": ActivityCategory.ADVENTURE,
        "duration_hours": 8.0, "difficulty": DifficultyLevel.HIGH,
        "languages": ["español", "inglés"], "min_participants": 2, "max_participants": 8,
        "base_price": (80.0, 130.0),
        "includes": ["guía de montaña certificado", "equipo de seguridad completo", "almuerzo de campo", "transporte desde Cuenca"],
        "meeting_point": "Hotel Crespo, Calle Larga, Cuenca (07:00 AM)",
    },
    {
        "name": "Visita Guiada a Machu Picchu",
        "description": "Tour de día completo a la ciudadela inca patrimonio de la humanidad con tren panorámico y guía arqueológico.",
        "city": "Lima", "country": "Perú",
        "category": ActivityCategory.CULTURAL_TOUR,
        "duration_hours": 12.0, "difficulty": DifficultyLevel.MEDIUM,
        "languages": ["español", "inglés", "francés"], "min_participants": 1, "max_participants": 16,
        "base_price": (120.0, 200.0),
        "includes": ["tren panorámico ida y vuelta", "entrada a Machu Picchu", "guía arqueológico certificado", "almuerzo buffet"],
        "meeting_point": "Hotel JW Marriott Lima, lobby (04:30 AM)",
    },
    {
        "name": "Tour Gastronómico por el Mercado de San Miguel",
        "description": "Degustación guiada de tapas, jamón ibérico, quesos y vinos en el mercado más emblemático de Madrid.",
        "city": "Madrid", "country": "España",
        "category": ActivityCategory.GASTRONOMY,
        "duration_hours": 2.0, "difficulty": DifficultyLevel.LOW,
        "languages": ["español", "inglés"], "min_participants": 1, "max_participants": 10,
        "base_price": (50.0, 80.0),
        "includes": ["10 degustaciones incluidas", "copa de vino o cava", "guía gastronómico experto"],
        "meeting_point": "Puerta principal del Mercado de San Miguel",
    },
    {
        "name": "Rafting en el Río Usumacinta",
        "description": "Descenso en balsa por uno de los ríos más caudalosos de México con rápidos clase III entre selva tropical.",
        "city": "Cancún", "country": "México",
        "category": ActivityCategory.ADVENTURE,
        "duration_hours": 5.0, "difficulty": DifficultyLevel.MEDIUM,
        "languages": ["español"], "min_participants": 4, "max_participants": 10,
        "base_price": (65.0, 95.0),
        "includes": ["equipo de rafting completo", "casco y chaleco salvavidas", "instructor certificado", "snack energético y agua"],
        "meeting_point": "Embarcadero Selva Maya (transporte incluido desde Cancún)",
    },
    {
        "name": "Sesión de Yoga al Amanecer en la Reserva Natural",
        "description": "Práctica de yoga hatha al aire libre al amanecer con vista a la cordillera andina, incluye desayuno saludable.",
        "city": "Bogotá", "country": "Colombia",
        "category": ActivityCategory.WELLNESS,
        "duration_hours": 2.0, "difficulty": DifficultyLevel.LOW,
        "languages": ["español", "inglés"], "min_participants": 1, "max_participants": 20,
        "base_price": (20.0, 40.0),
        "includes": ["esterilla de yoga", "instructor certificado", "desayuno saludable", "infusiones andinas"],
        "meeting_point": "Parque Natural Chicaque, entrada principal (06:00 AM)",
    },
    {
        "name": "Avistamiento de Aves en los Humedales de Pachacámac",
        "description": "Excursión matutina en bote por humedales costeros con más de 200 especies de aves registradas y guía ornitólogo.",
        "city": "Lima", "country": "Perú",
        "category": ActivityCategory.NATURE,
        "duration_hours": 6.0, "difficulty": DifficultyLevel.LOW,
        "languages": ["español", "inglés"], "min_participants": 2, "max_participants": 8,
        "base_price": (45.0, 75.0),
        "includes": ["bote de bajo impacto", "guía ornitólogo certificado", "binoculares profesionales", "desayuno campestre"],
        "meeting_point": "Embarcadero Pachacámac (transporte desde Lima incluido)",
    },
    {
        "name": "Clase de Tango y Cena Show en San Telmo",
        "description": "Clase interactiva de tango de 90 minutos con bailarines profesionales seguida de cena de 3 pasos y espectáculo.",
        "city": "Buenos Aires", "country": "Argentina",
        "category": ActivityCategory.CULTURAL_TOUR,
        "duration_hours": 4.0, "difficulty": DifficultyLevel.LOW,
        "languages": ["español", "inglés"], "min_participants": 1, "max_participants": 20,
        "base_price": (75.0, 110.0),
        "includes": ["clase de tango 90 minutos", "cena de 3 pasos con maridaje", "espectáculo de tango profesional", "copa de vino Malbec"],
        "meeting_point": "La Catedral del Tango, Sarmiento 4006, San Telmo (19:30)",
    },
]


# ─── Mock repository ─────────────────────────────────────────────────────────


class MockActivityRepository(ActivityRepository):
    """
    In-memory activity repository implementation.

    Filters mock activities by destination, category and maximum price.
    Generates random spot availability for each query.
    """

    async def search_activities(
        self,
        destination: str,
        date: date,
        category: Optional[ActivityCategory] = None,
        max_price_per_person: Optional[float] = None,
    ) -> list[ActivityAvailability]:
        logger.info("MockActivityRepository: searching activities in '%s'", destination)

        results: list[ActivityAvailability] = []

        for data in _MOCK_ACTIVITIES:
            # Filter by destination (city or country, accent-insensitive, partial match)
            dest_norm = _normalize(destination)
            if (
                dest_norm not in _normalize(data["city"])
                and dest_norm not in _normalize(data["country"])
            ):
                continue

            # Filter by category
            if category is not None and data["category"] != category:
                continue

            # Generate random price within base range
            price_min, price_max = data["base_price"]
            price = round(random.uniform(price_min, price_max), 2)

            # Filter by maximum price
            if max_price_per_person is not None and price > max_price_per_person:
                continue

            activity = Activity(
                id=str(uuid.uuid4()),
                name=data["name"],
                description=data["description"],
                city=data["city"],
                country=data["country"],
                category=data["category"],
                duration_hours=data["duration_hours"],
                difficulty=data["difficulty"],
                languages=data["languages"],
                min_participants=data["min_participants"],
                max_participants=data["max_participants"],
            )

            spots = random.randint(data["min_participants"], data["max_participants"])

            results.append(
                ActivityAvailability(
                    activity=activity,
                    activity_date=date,
                    available_spots=spots,
                    price_per_person=price,
                    currency="USD",
                    includes=data["includes"],
                    meeting_point=data["meeting_point"],
                )
            )

        return results
