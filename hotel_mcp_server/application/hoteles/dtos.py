"""
Application Layer – DTOs del producto Hoteles.

Esquemas Pydantic v2 para la entrada y salida del caso de uso de hoteles.
Desacoplan la representación externa de los datos de las entidades del dominio.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from hotel_mcp_server.domain.hoteles.entities import Amenity


# ─── Request DTO ─────────────────────────────────────────────────────────────


class BuscarHotelesRequest(BaseModel):
    """Esquema de entrada para la búsqueda de hoteles."""

    destino: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Ciudad o región de destino",
        examples=["Cancún", "Madrid", "Buenos Aires"],
    )
    fecha_entrada: date = Field(
        ...,
        description="Fecha de check-in (YYYY-MM-DD)",
    )
    fecha_salida: date = Field(
        ...,
        description="Fecha de check-out (YYYY-MM-DD)",
    )
    estrellas: Optional[int] = Field(
        None,
        ge=1,
        le=5,
        description="Filtrar por categoría de estrellas (1-5)",
    )
    amenities: Optional[list[Amenity]] = Field(
        None,
        description="Filtrar por amenidades deseadas",
    )

    @model_validator(mode="after")
    def validar_fechas(self) -> "BuscarHotelesRequest":
        if self.fecha_salida <= self.fecha_entrada:
            raise ValueError("La fecha de salida debe ser posterior a la de entrada")
        return self


# ─── Response DTOs ───────────────────────────────────────────────────────────


class HotelDisponibleResponse(BaseModel):
    """Representación de un hotel disponible en la respuesta."""

    hotel_id: str
    nombre: str
    ciudad: str
    pais: str
    estrellas: int
    amenities: list[str]
    fecha_entrada: date
    fecha_salida: date
    habitaciones_disponibles: int
    precio_por_noche: float
    moneda: str
    precio_total: float = Field(description="Precio total estimado de la estadía")


class BuscarHotelesResponse(BaseModel):
    """Esquema de salida para la búsqueda de hoteles."""

    destino: str
    total_resultados: int
    hoteles: list[HotelDisponibleResponse]
