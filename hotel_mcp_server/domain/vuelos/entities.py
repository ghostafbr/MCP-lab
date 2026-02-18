"""
Domain Layer – Entidades de negocio del dominio Vuelos.

Define los objetos de valor y entidades del dominio de vuelos comerciales.
Son clases Pydantic v2 inmutables (frozen) para garantizar integridad referencial.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ─── Value Objects ───────────────────────────────────────────────────────────


class TipoClase(str, Enum):
    """Clase de servicio en el vuelo."""

    ECONOMICA = "economica"
    EJECUTIVA = "ejecutiva"
    PRIMERA = "primera"


class TipoVuelo(str, Enum):
    """Tipo de servicio operativo del vuelo."""

    DIRECTO = "directo"
    CONEXION = "conexion"


# ─── Entities ────────────────────────────────────────────────────────────────


class Vuelo(BaseModel):
    """Entidad que representa un vuelo comercial."""

    model_config = {"frozen": True}

    id: str = Field(..., description="Identificador único del vuelo")
    numero_vuelo: str = Field(..., description="Código del vuelo, ej: IB3402")
    aerolinea: str = Field(..., description="Nombre de la aerolínea")
    origen: str = Field(..., description="Ciudad de origen")
    codigo_origen: str = Field(..., description="Código IATA del aeropuerto de origen, ej: MAD")
    destino: str = Field(..., description="Ciudad de destino")
    codigo_destino: str = Field(..., description="Código IATA del aeropuerto de destino")
    tipo: TipoVuelo = Field(default=TipoVuelo.DIRECTO)
    escalas: list[str] = Field(default_factory=list, description="Ciudades de escala intermedias")
    duracion_minutos: int = Field(..., gt=0, description="Duración total del vuelo en minutos")


class DisponibilidadVuelo(BaseModel):
    """Disponibilidad y tarifa de un vuelo en una fecha concreta."""

    model_config = {"frozen": True}

    vuelo: Vuelo
    fecha_salida: datetime = Field(..., description="Fecha y hora de salida")
    fecha_llegada: datetime = Field(..., description="Fecha y hora de llegada estimada")
    clase: TipoClase = Field(..., description="Clase de servicio")
    asientos_disponibles: int = Field(..., ge=0, description="Asientos disponibles en esa clase")
    precio_por_persona: float = Field(..., gt=0, description="Precio por pasajero")
    moneda: str = Field(default="USD", description="Código de moneda ISO 4217")
    equipaje_incluido: bool = Field(default=False, description="Equipaje facturado incluido en el precio")
    cancelacion_gratuita: bool = Field(default=False, description="Permite cancelación sin cargo")
