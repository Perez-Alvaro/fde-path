"""Contrato de datos Pydantic v2 para partes de personal y chunks RAG."""

import calendar
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


class Quincena(str, Enum):
    """Período quincenal del parte de personal."""

    PRIMERA = "1ra_quincena"  # Días 1 al 15
    SEGUNDA = "2da_quincena"  # Días 16 al 31


class ConvenioTipo(str, Enum):
    """Tipo de convenio laboral aplicable."""

    BASE = "CONVENIO_BASE"
    JERARQUICO = "JERARQUICO"


class RegistroDiario(BaseModel):
    """Detalle de jornada diaria consignado en el parte."""

    dia_mes: int = Field(..., ge=1, le=31, description="Día del mes consignado en el parte")
    estado_jornada: str = Field(
        ..., min_length=1, description="Ej: TRABAJADO, FRANCO, VIAJE, PERMANENCIA"
    )
    equipo_o_zona: Optional[str] = Field(
        default=None, description="Código de equipo, base o zona (ej: SFI, BASE)"
    )
    horas_normales: float = Field(default=0.0, ge=0, le=24)
    horas_extra_50: float = Field(default=0.0, ge=0, le=24)
    horas_extra_100: float = Field(default=0.0, ge=0, le=24)
    horas_nocturnas_50: float = Field(default=0.0, ge=0, le=24)
    horas_nocturnas_100: float = Field(default=0.0, ge=0, le=24)
    es_franco_trabajado: bool = Field(default=False, description="Abreviatura F.T.")
    es_franco_compensatorio: bool = Field(default=False, description="Abreviatura F.C.")
    es_feriado_trabajado: bool = Field(default=False, description="Abreviatura F.N.T.")
    traslado_transitorio: bool = Field(default=False, description="Abreviatura T.T.")
    observacion: Optional[str] = Field(default=None, description="Detalle de tarea o novedad del día")


class PartePersonalContrato(BaseModel):
    """Contrato principal del parte quincenal de personal."""

    documento_id: str = Field(..., description="Identificador único sintético o de archivo")
    formulario_codigo: str = Field(default="SFI-PD-001")
    empresa_o_base: str = Field(default="SAN FRANCISCO")
    empleado_nombre: str = Field(..., min_length=2)
    legajo: str = Field(..., pattern=r"^\d{3,6}$", description="Número de legajo del empleado")
    sector: str = Field(..., description="Ej: Mantenimiento, Mto. Electrico, Soldadura")
    convenio: ConvenioTipo
    quincena: Quincena
    mes: int = Field(..., ge=1, le=12)
    anio: int = Field(..., ge=2020, le=2100)
    validado_rrhh: bool = Field(default=False)
    firma_empleado: bool = Field(default=True)
    firma_jefe_directo: bool = Field(default=False)
    firma_superior_n2: bool = Field(default=False)
    registros_diarios: list[RegistroDiario] = Field(default_factory=list)
    observaciones_generales: Optional[str] = None

    @model_validator(mode="after")
    def validar_rango_quincena_y_calendario(self) -> "PartePersonalContrato":
        """Valida que cada día pertenezca a la quincena y exista en el mes/año."""
        max_dia_mes = calendar.monthrange(self.anio, self.mes)[1]
        for r in self.registros_diarios:
            if r.dia_mes > max_dia_mes:
                raise ValueError(
                    f"Día {r.dia_mes} no existe en {self.mes:02d}/{self.anio} (máximo {max_dia_mes})"
                )
            if self.quincena == Quincena.PRIMERA and not (1 <= r.dia_mes <= 15):
                raise ValueError(f"Día {r.dia_mes} no corresponde a la 1ra quincena")
            if self.quincena == Quincena.SEGUNDA and not (16 <= r.dia_mes <= max_dia_mes):
                raise ValueError(f"Día {r.dia_mes} no corresponde a la 2da quincena")
        return self


class RagChunkContrato(BaseModel):
    """Unidad lista para indexar en un vector store / motor híbrido RAG."""

    chunk_id: str
    content: str = Field(..., min_length=10, description="Texto narrativo/estructurado para embedding")
    metadata: dict[str, str | int | float | bool] = Field(
        ...,
        description="Campos planos para filtrado exacto en RAG (legajo, anio, mes, quincena, sector)",
    )
    source_type: Literal["parte_resumen", "novedad_diaria", "glosario_abreviaturas"] = (
        "parte_resumen"
    )
