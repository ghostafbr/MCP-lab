"""
Application Layer – DTOs del producto Actividades.

Esquemas Pydantic v2 para la entrada y salida del caso de uso de actividades.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field

from hotel_mcp_server.domain.actividades.entities import CategoriaActividad, NivelDificultad


# ─── Request DTO ─────────────────────────────────────────────────────────────


class BuscarActividadesRequest(BaseModel):
    """Esquema de entrada para la búsqueda de actividades turísticas."""

    destino: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Ciudad o región de destino",
        examples=["Cancún", "Bogotá", "Lima"],
    )
    fecha: date = Field(
        ...,
        description="Fecha de realización de la actividad (YYYY-MM-DD)",
    )
    categoria: Optional[CategoriaActividad] = Field(
        None,
        description=(
            "Filtrar por categoría: tour_cultural, aventura, gastronomia, "
            "naturaleza, deporte_acuatico o bienestar. Opcional."
        ),
    )
    max_precio_por_persona: Optional[float] = Field(
        None,
        gt=0,
        description="Precio máximo por persona en USD. Opcional.",
    )


# ─── Response DTOs ───────────────────────────────────────────────────────────


class ActividadDisponibleResponse(BaseModel):
    """Representación de una actividad disponible en la respuesta."""

    actividad_id: str
    nombre: str
    descripcion: str
    ciudad: str
    pais: str
    categoria: str
    duracion_horas: float
    nivel_dificultad: str
    idiomas: list[str]
    max_participantes: int
    fecha: date
    plazas_disponibles: int
    precio_por_persona: float
    moneda: str
    incluye: list[str]
    punto_encuentro: str


class BuscarActividadesResponse(BaseModel):
    """Esquema de salida para la búsqueda de actividades."""

    destino: str
    fecha: date
    total_resultados: int
    actividades: list[ActividadDisponibleResponse]
