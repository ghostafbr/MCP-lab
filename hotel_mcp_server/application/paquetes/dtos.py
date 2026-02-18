"""
Application Layer – DTOs del producto Paquetes.

Esquemas Pydantic v2 para la entrada y salida del caso de uso de paquetes de viaje.
Un paquete combina hoteles + vuelos + actividades en una sola búsqueda coordinada.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from hotel_mcp_server.application.actividades.dtos import ActividadDisponibleResponse
from hotel_mcp_server.application.hoteles.dtos import HotelDisponibleResponse
from hotel_mcp_server.application.vuelos.dtos import VueloDisponibleResponse


# ─── Request DTO ─────────────────────────────────────────────────────────────


class BuscarPaqueteRequest(BaseModel):
    """Esquema de entrada para la búsqueda de paquete de viaje completo."""

    origen: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Ciudad de origen para el vuelo (ej: 'Madrid', 'Bogotá')",
    )
    destino: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Ciudad o destino del viaje (hoteles y actividades en este destino)",
    )
    fecha_entrada: date = Field(
        ...,
        description="Fecha de llegada al destino / check-in del hotel (YYYY-MM-DD)",
    )
    fecha_salida: date = Field(
        ...,
        description="Fecha de salida del destino / check-out del hotel (YYYY-MM-DD)",
    )
    pasajeros: int = Field(
        default=1,
        ge=1,
        le=9,
        description="Número de pasajeros/viajeros",
    )
    incluir_actividades: bool = Field(
        default=True,
        description="Si se deben buscar actividades disponibles en el destino",
    )

    @model_validator(mode="after")
    def validar_fechas(self) -> "BuscarPaqueteRequest":
        if self.fecha_salida <= self.fecha_entrada:
            raise ValueError("La fecha de salida debe ser posterior a la de entrada")
        return self


# ─── Response DTOs ───────────────────────────────────────────────────────────


class ResumenPrecioMinimo(BaseModel):
    """Precio mínimo estimado del paquete combinando la opción más barata de cada categoría."""

    vuelo_minimo_por_persona: Optional[float] = None
    hotel_minimo_por_noche: Optional[float] = None
    noches: int
    paquete_minimo_estimado: float = Field(
        description="Suma del vuelo más barato + hotel más barato × noches (por pasajero)"
    )
    moneda: str = "USD"


class BuscarPaqueteResponse(BaseModel):
    """Esquema de salida para la búsqueda de paquete de viaje completo."""

    origen: str
    destino: str
    fecha_entrada: date
    fecha_salida: date
    noches: int
    pasajeros: int
    vuelos_disponibles: list[VueloDisponibleResponse]
    hoteles_disponibles: list[HotelDisponibleResponse]
    actividades_disponibles: list[ActividadDisponibleResponse]
    precio_minimo_estimado: ResumenPrecioMinimo
    total_opciones: dict[str, int]
