from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal, Optional, Union

from pydantic import BaseModel, Field, field_validator

TipoEvento = Literal["temperatura", "puerta", "alarma_manual", "movimiento", "vibracion", "humo"]


class RawEvent(BaseModel):
    sensor_id: str = Field(..., description="Identificador del sensor, p.ej. 'S-104'")
    tipo: TipoEvento = Field(..., description="Tipo de evento")
    valor: Union[float, int, str, bool] = Field(..., description="Valor del evento (depende del tipo)")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Marca de tiempo en UTC"
    )
    # Campos opcionales por si quieres enriquecer (no obligatorios para la práctica)
    parque_id: Optional[str] = None
    ubicacion: Optional[str] = None
    unidad: Optional[str] = None  # p.ej. 'C', 'ppm', 'mm/s'

    @field_validator("tipo")
    @classmethod
    def normalize_tipo(cls, v: str) -> str:
        return v.lower()

    @field_validator("valor")
    @classmethod
    def coerce_valor(cls, v: Any) -> Any:
        # Limpieza básica: convierte strings numéricos a número; normaliza strings a minúsculas
        if isinstance(v, str):
            vs = v.strip()
            try:
                if "." in vs or "," in vs:
                    return float(vs.replace(",", "."))
                return int(vs)
            except Exception:
                return vs.lower()
        return v


class ProcessedAlert(BaseModel):
    alerta: str                   # Título: p.ej. "Temperatura crítica"
    nivel: Literal["verde", "amarillo", "rojo"]
    mensaje: str                  # Descripción amigable
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    sensor_id: str
    tipo: TipoEvento
    valor: Union[float, int, str, bool]
    # opcionales para UI
    parque_id: Optional[str] = None
    ubicacion: Optional[str] = None