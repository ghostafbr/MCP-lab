"""
Application Layer – DTOs del producto Vuelos.

Esquemas Pydantic v2 para la entrada y salida del caso de uso de vuelos.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from hotel_mcp_server.domain.vuelos.entities import TipoClase


# ─── Request DTO ─────────────────────────────────────────────────────────────


class BuscarVuelosRequest(BaseModel):
    """Esquema de entrada para la búsqueda de vuelos."""

    origen: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Ciudad o código IATA de origen (ej: 'Madrid', 'MAD')",
        examples=["Madrid", "Bogotá", "MAD"],
    )
    destino: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Ciudad o código IATA de destino (ej: 'Cancún', 'CUN')",
        examples=["Cancún", "Buenos Aires", "CUN"],
    )
    fecha_salida: date = Field(
        ...,
        description="Fecha de salida (YYYY-MM-DD)",
    )
    fecha_regreso: Optional[date] = Field(
        None,
        description="Fecha de regreso para vuelo de ida y vuelta (YYYY-MM-DD). Opcional.",
    )
    pasajeros: int = Field(
        default=1,
        ge=1,
        le=9,
        description="Número de pasajeros (1-9)",
    )
    clase: Optional[TipoClase] = Field(
        None,
        description="Clase de servicio deseada: economica, ejecutiva o primera. Opcional.",
    )

    @model_validator(mode="after")
    def validar_fechas(self) -> "BuscarVuelosRequest":
        if self.fecha_regreso and self.fecha_regreso <= self.fecha_salida:
            raise ValueError("La fecha de regreso debe ser posterior a la fecha de salida")
        return self


# ─── Response DTOs ───────────────────────────────────────────────────────────


class VueloDisponibleResponse(BaseModel):
    """Representación de un vuelo disponible en la respuesta."""

    vuelo_id: str
    numero_vuelo: str
    aerolinea: str
    origen: str
    codigo_origen: str
    destino: str
    codigo_destino: str
    fecha_salida: datetime
    fecha_llegada: datetime
    duracion_minutos: int
    tipo: str
    escalas: list[str]
    clase: str
    asientos_disponibles: int
    precio_por_persona: float
    precio_total: float = Field(description="Precio total (precio_por_persona × pasajeros)")
    moneda: str
    equipaje_incluido: bool
    cancelacion_gratuita: bool


class BuscarVuelosResponse(BaseModel):
    """Esquema de salida para la búsqueda de vuelos."""

    origen: str
    destino: str
    fecha_salida: date
    fecha_regreso: Optional[date]
    pasajeros: int
    total_resultados: int
    vuelos: list[VueloDisponibleResponse]
