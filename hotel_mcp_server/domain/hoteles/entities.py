"""
Domain Layer – Entidades de negocio del dominio Hoteles.

Define los objetos de valor y entidades del dominio de disponibilidad
hotelera. Son clases Pydantic v2 inmutables (frozen) para garantizar
integridad referencial.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ─── Value Objects ───────────────────────────────────────────────────────────


class Amenity(str, Enum):
    """Amenidades disponibles en un hotel."""

    WIFI = "wifi"
    PISCINA = "piscina"
    GIMNASIO = "gimnasio"
    ESTACIONAMIENTO = "estacionamiento"
    RESTAURANTE = "restaurante"
    SPA = "spa"
    BAR = "bar"
    AIRE_ACONDICIONADO = "aire_acondicionado"
    DESAYUNO_INCLUIDO = "desayuno_incluido"
    PET_FRIENDLY = "pet_friendly"


# ─── Entities ────────────────────────────────────────────────────────────────


class Hotel(BaseModel):
    """Entidad que representa un hotel."""

    model_config = {"frozen": True}

    id: str = Field(..., description="Identificador único del hotel")
    nombre: str = Field(..., min_length=1, description="Nombre del hotel")
    direccion: str = Field(..., description="Dirección física")
    ciudad: str = Field(..., description="Ciudad donde se ubica")
    pais: str = Field(..., description="País donde se ubica")
    estrellas: int = Field(..., ge=1, le=5, description="Categoría en estrellas (1-5)")
    amenities: list[Amenity] = Field(default_factory=list, description="Lista de amenidades")
    imagen_url: Optional[str] = Field(None, description="URL de imagen representativa")


class Disponibilidad(BaseModel):
    """Entidad que representa la disponibilidad de un hotel en un rango de fechas."""

    model_config = {"frozen": True}

    hotel: Hotel
    fecha_entrada: date = Field(..., description="Fecha de check-in")
    fecha_salida: date = Field(..., description="Fecha de check-out")
    habitaciones_disponibles: int = Field(..., ge=0, description="Habitaciones libres")
    precio_por_noche: float = Field(..., gt=0, description="Precio por noche en USD")
    moneda: str = Field(default="USD", description="Código de moneda ISO 4217")
