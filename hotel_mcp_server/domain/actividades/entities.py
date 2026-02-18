"""
Domain Layer – Entidades de negocio del dominio Actividades.

Define los objetos de valor y entidades del dominio de actividades y tours turísticos.
Son clases Pydantic v2 inmutables (frozen) para garantizar integridad referencial.
"""

from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


# ─── Value Objects ───────────────────────────────────────────────────────────


class CategoriaActividad(str, Enum):
    """Categorías de actividades turísticas."""

    TOUR_CULTURAL = "tour_cultural"
    AVENTURA = "aventura"
    GASTRONOMIA = "gastronomia"
    NATURALEZA = "naturaleza"
    DEPORTE_ACUATICO = "deporte_acuatico"
    BIENESTAR = "bienestar"


class NivelDificultad(str, Enum):
    """Nivel de dificultad física de la actividad."""

    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"


# ─── Entities ────────────────────────────────────────────────────────────────


class Actividad(BaseModel):
    """Entidad que representa una actividad o tour turístico."""

    model_config = {"frozen": True}

    id: str = Field(..., description="Identificador único de la actividad")
    nombre: str = Field(..., min_length=1, description="Nombre de la actividad")
    descripcion: str = Field(..., description="Descripción detallada de la actividad")
    ciudad: str = Field(..., description="Ciudad donde se realiza")
    pais: str = Field(..., description="País donde se realiza")
    categoria: CategoriaActividad = Field(..., description="Categoría de la actividad")
    duracion_horas: float = Field(..., gt=0, description="Duración aproximada en horas")
    nivel_dificultad: NivelDificultad = Field(
        default=NivelDificultad.BAJA, description="Nivel de dificultad física"
    )
    idiomas: list[str] = Field(
        default_factory=list, description="Idiomas en que se ofrece la actividad"
    )
    min_participantes: int = Field(default=1, ge=1, description="Mínimo de participantes requeridos")
    max_participantes: int = Field(..., ge=1, description="Máximo de participantes permitidos")


class DisponibilidadActividad(BaseModel):
    """Disponibilidad de una actividad en una fecha concreta."""

    model_config = {"frozen": True}

    actividad: Actividad
    fecha: date = Field(..., description="Fecha de realización de la actividad")
    plazas_disponibles: int = Field(..., ge=0, description="Plazas disponibles para esa fecha")
    precio_por_persona: float = Field(..., gt=0, description="Precio por participante")
    moneda: str = Field(default="USD", description="Código de moneda ISO 4217")
    incluye: list[str] = Field(
        default_factory=list,
        description="Lista de lo que incluye: guía, transporte, equipo, comida, etc.",
    )
    punto_encuentro: str = Field(
        default="", description="Lugar de salida o punto de encuentro"
    )
