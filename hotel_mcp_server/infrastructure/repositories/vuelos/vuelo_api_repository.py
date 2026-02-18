"""
Infrastructure Layer – Implementación mock del repositorio de vuelos.

Adaptador in-memory que implementa el puerto VueloRepository.
Incluye 10 vuelos de demostración entre ciudades latinoamericanas y españolas.
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import date, datetime, timedelta
from typing import Optional

from hotel_mcp_server.domain.vuelos.entities import (
    DisponibilidadVuelo,
    TipoClase,
    TipoVuelo,
    Vuelo,
)
from hotel_mcp_server.domain.vuelos.repositories import VueloRepository, VueloRepositoryError

logger = logging.getLogger(__name__)


def _normalizar(texto: str) -> str:
    """Normaliza texto para búsqueda: minúsculas y sin tildes."""
    import unicodedata
    return unicodedata.normalize("NFD", texto.lower()).encode("ascii", "ignore").decode("ascii")


# ─── Datos de demostración ───────────────────────────────────────────────────

_MOCK_VUELOS: list[dict] = [
    {
        "numero_vuelo": "IB3402", "aerolinea": "Iberia",
        "origen": "Madrid", "codigo_origen": "MAD",
        "destino": "Buenos Aires", "codigo_destino": "EZE",
        "tipo": TipoVuelo.DIRECTO, "escalas": [],
        "duracion_minutos": 750,
        "hora_salida": "23:00",
    },
    {
        "numero_vuelo": "AV204", "aerolinea": "Avianca",
        "origen": "Bogotá", "codigo_origen": "BOG",
        "destino": "Cancún", "codigo_destino": "CUN",
        "tipo": TipoVuelo.DIRECTO, "escalas": [],
        "duracion_minutos": 195,
        "hora_salida": "06:30",
    },
    {
        "numero_vuelo": "LA800", "aerolinea": "LATAM Airlines",
        "origen": "Lima", "codigo_origen": "LIM",
        "destino": "Madrid", "codigo_destino": "MAD",
        "tipo": TipoVuelo.DIRECTO, "escalas": [],
        "duracion_minutos": 720,
        "hora_salida": "21:15",
    },
    {
        "numero_vuelo": "AM490", "aerolinea": "Aeroméxico",
        "origen": "Cancún", "codigo_origen": "CUN",
        "destino": "Madrid", "codigo_destino": "MAD",
        "tipo": TipoVuelo.DIRECTO, "escalas": [],
        "duracion_minutos": 600,
        "hora_salida": "22:45",
    },
    {
        "numero_vuelo": "IB6841", "aerolinea": "Iberia",
        "origen": "Madrid", "codigo_origen": "MAD",
        "destino": "Bogotá", "codigo_destino": "BOG",
        "tipo": TipoVuelo.DIRECTO, "escalas": [],
        "duracion_minutos": 570,
        "hora_salida": "11:00",
    },
    {
        "numero_vuelo": "AV965", "aerolinea": "Avianca",
        "origen": "Buenos Aires", "codigo_origen": "EZE",
        "destino": "Bogotá", "codigo_destino": "BOG",
        "tipo": TipoVuelo.DIRECTO, "escalas": [],
        "duracion_minutos": 330,
        "hora_salida": "08:20",
    },
    {
        "numero_vuelo": "LA504", "aerolinea": "LATAM Airlines",
        "origen": "Lima", "codigo_origen": "LIM",
        "destino": "Cuenca", "codigo_destino": "CUE",
        "tipo": TipoVuelo.CONEXION, "escalas": ["Guayaquil"],
        "duracion_minutos": 145,
        "hora_salida": "07:00",
    },
    {
        "numero_vuelo": "G3100", "aerolinea": "Gol Linhas Aéreas",
        "origen": "Buenos Aires", "codigo_origen": "EZE",
        "destino": "Lima", "codigo_destino": "LIM",
        "tipo": TipoVuelo.CONEXION, "escalas": ["São Paulo"],
        "duracion_minutos": 420,
        "hora_salida": "14:30",
    },
    {
        "numero_vuelo": "UX050", "aerolinea": "Air Europa",
        "origen": "Madrid", "codigo_origen": "MAD",
        "destino": "Cancún", "codigo_destino": "CUN",
        "tipo": TipoVuelo.DIRECTO, "escalas": [],
        "duracion_minutos": 660,
        "hora_salida": "09:30",
    },
    {
        "numero_vuelo": "CM212", "aerolinea": "Copa Airlines",
        "origen": "Bogotá", "codigo_origen": "BOG",
        "destino": "Lima", "codigo_destino": "LIM",
        "tipo": TipoVuelo.DIRECTO, "escalas": [],
        "duracion_minutos": 210,
        "hora_salida": "10:45",
    },
]

_PRECIOS_BASE: dict[TipoClase, tuple[float, float]] = {
    TipoClase.ECONOMICA:  (150.0, 800.0),
    TipoClase.EJECUTIVA:  (800.0, 3000.0),
    TipoClase.PRIMERA:    (3000.0, 8000.0),
}


# ─── Repositorio Mock ────────────────────────────────────────────────────────


class MockVueloRepository(VueloRepository):
    """
    Implementación in-memory del repositorio de vuelos.

    Filtra los vuelos mock por origen, destino y clase.
    Genera precios y disponibilidad aleatoria para cada consulta.
    """

    async def buscar_vuelos(
        self,
        origen: str,
        destino: str,
        fecha_salida: date,
        fecha_regreso: Optional[date] = None,
        pasajeros: int = 1,
        clase: Optional[TipoClase] = None,
    ) -> list[DisponibilidadVuelo]:
        logger.info(
            "MockVueloRepository: buscando vuelos de '%s' a '%s'", origen, destino
        )

        resultados: list[DisponibilidadVuelo] = []
        clases_a_buscar = [clase] if clase else list(TipoClase)

        for data in _MOCK_VUELOS:
            # Filtrar por origen (ciudad o código IATA, sin tildes, case-insensitive)
            origen_norm = _normalizar(origen)
            if (
                origen_norm not in _normalizar(data["origen"])
                and origen_norm not in data["codigo_origen"].lower()
            ):
                continue

            # Filtrar por destino (ciudad o código IATA, sin tildes, case-insensitive)
            destino_norm = _normalizar(destino)
            if (
                destino_norm not in _normalizar(data["destino"])
                and destino_norm not in data["codigo_destino"].lower()
            ):
                continue

            vuelo = Vuelo(
                id=str(uuid.uuid4()),
                numero_vuelo=data["numero_vuelo"],
                aerolinea=data["aerolinea"],
                origen=data["origen"],
                codigo_origen=data["codigo_origen"],
                destino=data["destino"],
                codigo_destino=data["codigo_destino"],
                tipo=data["tipo"],
                escalas=data["escalas"],
                duracion_minutos=data["duracion_minutos"],
            )

            # Construir fecha/hora de salida y llegada
            hora_h, hora_m = map(int, data["hora_salida"].split(":"))
            dt_salida = datetime(
                fecha_salida.year, fecha_salida.month, fecha_salida.day, hora_h, hora_m
            )
            dt_llegada = dt_salida + timedelta(minutes=data["duracion_minutos"])

            # Generar una disponibilidad por cada clase solicitada
            for tipo_clase in clases_a_buscar:
                precio_min, precio_max = _PRECIOS_BASE[tipo_clase]
                # Vuelos con escalas son ligeramente más baratos en económica
                if data["tipo"] == TipoVuelo.CONEXION and tipo_clase == TipoClase.ECONOMICA:
                    precio_max *= 0.85

                precio = round(random.uniform(precio_min, precio_max), 2)
                asientos = random.randint(0, 30)

                # Solo incluir si hay asientos suficientes
                if asientos < pasajeros:
                    continue

                resultados.append(
                    DisponibilidadVuelo(
                        vuelo=vuelo,
                        fecha_salida=dt_salida,
                        fecha_llegada=dt_llegada,
                        clase=tipo_clase,
                        asientos_disponibles=asientos,
                        precio_por_persona=precio,
                        moneda="USD",
                        equipaje_incluido=(tipo_clase != TipoClase.ECONOMICA),
                        cancelacion_gratuita=(tipo_clase == TipoClase.PRIMERA),
                    )
                )

        return resultados
