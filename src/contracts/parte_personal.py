"""Contratos de datos Pydantic v2 para partes de personal, motor PE2, Export (23 cols) y RAG."""

import calendar
from datetime import date
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


class Quincena(str, Enum):
    """Período quincenal del parte de personal."""

    PRIMERA = "1ra_quincena"  # 1 al 15
    SEGUNDA = "2da_quincena"  # 16 al 31


class ConvenioTipo(str, Enum):
    """Tipo de convenio laboral aplicable."""

    BASE = "CONVENIO_BASE"
    JERARQUICO = "JERARQUICO"


class CategoriaParte(str, Enum):
    """Categoría de clasificación devuelta por el motor LLM (PE2)."""

    PARTE_VALIDO = "parte_valido"
    PARTE_AMBIGUO_HITL = "parte_ambiguo_requiere_hitl"
    FUERA_DE_TEMA = "fuera_de_tema"


class FeriadoOFrancoTrabajado(str, Enum):
    """Valores permitidos en columna Fdo/FT de CargaDeParte."""

    FERIADO = "Feriado"
    FRANCO_TRABAJADO = "Fco Trabajado"


class EstadoFranco(str, Enum):
    """Valores permitidos en columna Franco de CargaDeParte."""

    CERO = "0"
    FRANCO_GOZADO = "Franco Gozado"


class DesarraigoOPermanencia(str, Enum):
    """Valores permitidos en columna Desar/Perm de CargaDeParte."""

    DESARRAIGO = "Desarraigo"
    PERMANENCIA = "Permanencia"


class TipoTrasladoTemporario(str, Enum):
    """Modalidades de traslado temporario según ReciboNomina VARIABLES."""

    NINGUNO = "ninguno"
    PORC_10 = "10%"
    PORC_20 = "20%"


class DiagramaTrabajo(str, Enum):
    """Diagramas de turno operativos en mantenimiento."""

    D14X7 = "14x7"
    D10X5 = "10x5"
    D8X4 = "8x4"
    D7X7_PERMANENCIA = "7x7_PERMANENCIA"
    FULL_TIME_SUPERVISOR = "FULL_TIME_SUPERVISOR"


class RolTitular(str, Enum):
    """Rol del titular que presenta el parte SFI-PD-001."""

    OPERARIO = "OPERARIO"
    SUPERVISOR = "SUPERVISOR"


class AprobadorHITL(str, Enum):
    """Rol humano responsable de aprobar antes de emitir Excel/CSV."""

    SUPERVISOR = "SUPERVISOR"
    JEFE_AREA = "JEFE_AREA"


class RegistroDiario(BaseModel):
    """Detalle de jornada diaria consignado en el parte (contrato RAG/sintético base)."""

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


# ==============================================================================
# Contratos Pre-Entrega 2 y Pipeline de 3 Etapas (CargaDeParte -> Export -> Variables)
# ==============================================================================


class Entrada(BaseModel):
    """Contrato de entrada al motor LLM (consulta/transcripción del parte SFI-PD-001)."""

    id_legajo: str = Field(..., pattern=r"^\d{3,6}$", description="Id Legajo sintético")
    apellido: str = Field(..., min_length=2)
    nombres: str = Field(..., min_length=2)
    codigo_puesto: str = Field(default="MEC", min_length=2, max_length=15)
    puesto: str = Field(default="Técnico de Mantenimiento", min_length=3)
    id_centro_coste: str = Field(default="CC-1001", pattern=r"^[A-Z0-9-]{3,16}$")
    centro_coste: str = Field(default="Taller Base Norte", min_length=3)
    convenio: ConvenioTipo = ConvenioTipo.BASE
    diagrama: DiagramaTrabajo = DiagramaTrabajo.D14X7
    titular_rol: RolTitular = RolTitular.OPERARIO
    fecha_inicio_periodo: date
    fecha_fin_periodo: date
    texto_parte_crudo: str = Field(
        ...,
        min_length=10,
        description="Transcripción o consulta cruda del parte manuscrito SFI-PD-001",
    )

    @model_validator(mode="after")
    def validar_rango_periodo(self) -> "Entrada":
        """Verifica que el rango del período sea coherente (<= 35 días)."""
        if self.fecha_fin_periodo < self.fecha_inicio_periodo:
            raise ValueError("fecha_fin_periodo no puede ser anterior a fecha_inicio_periodo")
        if (self.fecha_fin_periodo - self.fecha_inicio_periodo).days > 35:
            raise ValueError("El período no puede superar los 35 días")
        return self


class FilaCargaParte(BaseModel):

    fecha: date
    h_inicio: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    h_hasta: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    hs_trab: float = Field(default=0.0, ge=0.0, le=24.0)
    e_50: float = Field(default=0.0, ge=0.0, le=24.0)
    fdo_ft: Optional[FeriadoOFrancoTrabajado] = None
    franco: Optional[EstadoFranco] = None
    desar_perm: Optional[DesarraigoOPermanencia] = None
    equipo: Optional[str] = Field(default=None, max_length=20)
    viaje: float = Field(default=0.0, ge=0.0, le=24.0)
    traslado_temporario: TipoTrasladoTemporario = TipoTrasladoTemporario.NINGUNO
    adicional_por_zona: bool = False
    guardia_pasiva: float = Field(default=0.0, ge=0.0, le=24.0)
    comentario: Optional[str] = Field(default=None, max_length=250)

    @model_validator(mode="after")
    def validar_consistencia_franco(self) -> "FilaCargaParte":
        """Un día marcado como Franco Gozado no puede registrar horas trabajadas."""
        if self.franco == EstadoFranco.FRANCO_GOZADO and self.hs_trab > 0.0:
            raise ValueError("Franco Gozado no puede tener hs_trab > 0")
        return self


class Salida(BaseModel):
    """Salida estructurada y validada devuelta por el motor LLM."""

    categoria: CategoriaParte
    resumen_interpretacion: str = Field(..., min_length=10)
    requiere_humano: bool
    confianza: float = Field(..., ge=0.0, le=1.0)
    motivo_revision: Optional[str] = None
    alertas_hitl: list[str] = Field(default_factory=list)
    filas_diarias: list[FilaCargaParte] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_reglas_salida(self) -> "Salida":
        """Impone coherencia entre categoría, confianza, filas extraídas y control HITL."""
        if self.categoria == CategoriaParte.FUERA_DE_TEMA:
            if self.filas_diarias:
                raise ValueError("Una consulta fuera_de_tema debe devolver filas_diarias vacías")
            if not self.requiere_humano:
                raise ValueError("Una consulta fuera_de_tema debe marcar requiere_humano=True")
        if self.categoria == CategoriaParte.PARTE_VALIDO and not self.filas_diarias:
            raise ValueError("parte_valido debe incluir al menos una fila en filas_diarias")
        if self.confianza < 0.8 and not self.requiere_humano:
            raise ValueError("Si confianza < 0.8 es obligatorio requiere_humano=True")
        return self


class ConfigReglasLiquidacion(BaseModel):
    """Variables parametrizables para cálculo determinístico y simulación de escenarios."""

    hs_basico_implicito: float = Field(default=8.0, ge=0.0, le=12.0)
    hora_inicio_diurna: int = Field(default=8, ge=0, le=23)
    hora_fin_diurna: int = Field(default=20, ge=0, le=23)
    multiplicador_feriado: float = Field(default=2.0, ge=1.0)
    viandas_jornada_8h: float = Field(default=1.0, ge=0.0)
    viandas_jornada_mas_10h: float = Field(default=2.0, ge=0.0)
    vianda_des_mer_unidad: float = Field(default=0.5, ge=0.0, le=1.0)
    bonif_nocturna_factor: float = Field(default=1.0, ge=0.0)
    bonif_permanencia_factor: float = Field(default=1.0, ge=0.0)
    bonif_desarraigo_factor: float = Field(default=1.0, ge=0.0)
    traslado_temp_10_factor: float = Field(default=0.10, ge=0.0, le=1.0)
    traslado_temp_20_factor: float = Field(default=0.20, ge=0.0, le=1.0)
    nota_calibracion_rrhh: str = Field(
        default=(
            "Parámetros porcentuales de Desarraigo y Traslado Temporario 10%/20% "
            "sujetos a calibración con RRHH"
        )
    )


class RolTareasJob(BaseModel):
    """Bloque 1 de la hoja Export (CAR_ROL_TAREAS_JOB)."""

    codigo_puesto: str
    id_centro_coste: str


class FilaParteDiarioExport(BaseModel):
    """Bloque 2 de la hoja Export (CAR_MNG_PARTES_DIARIOS · 23 columnas exactas)."""

    fecha_parte_diario: date = Field(..., alias="Fecha de Parte Diario")
    horas_trabajadas: Optional[float] = Field(default=None, alias="Horas Trabajadas")
    horas_extras_50: Optional[float] = Field(default=None, alias="Horas extras al 50")
    horas_extras_100: Optional[float] = Field(default=None, alias="Horas extras al 100")
    horas_nocturnas: Optional[float] = Field(default=None, alias="Horas Nocturnas")
    horas_nocturna_50: Optional[float] = Field(default=None, alias="Horas Nocturna al 50")
    horas_nocturna_100: Optional[float] = Field(default=None, alias="Horas Nocturna al 100")
    horas_franco: Optional[float] = Field(default=None, alias="Horas Franco")
    feriado_nacional: Optional[float] = Field(default=None, alias="Feriado Nacional")
    dias_de_franco: Optional[float] = Field(default=None, alias="Dias de Franco")
    franco_gozado: Optional[float] = Field(default=None, alias="Franco Gozado")
    id_rol_tarea: str = Field(..., alias="Id Rol de Tarea")
    vianda_desayuno: Optional[float] = Field(default=None, alias="Vianda Desayuno")
    vianda_alm_cena: Optional[float] = Field(default=None, alias="Vianda Alm/Cena")
    vianda_acta: Optional[float] = Field(default=None, alias="Vianda Acta")
    adicional_por_zona: Optional[float] = Field(default=None, alias="Adicional por Zona")
    traslado: Optional[float] = Field(default=None, alias="Traslado")
    guardia_pasiva: Optional[float] = Field(default=None, alias="Guardia Pasiva")
    id_equipo: str = Field(default="0", alias="Id Equipo")
    id_yacimiento: str = Field(default="000", alias="Id Yacimiento")
    tiempo_de_viaje: float = Field(default=0.0, alias="Tiempo de Viaje")
    id_cliente: str = Field(default="0", alias="Id Cliente")
    comentario: Optional[str] = Field(default=None, alias="Comentario")

    model_config = {"populate_by_name": True}


class CabeceraParteDiarioExport(BaseModel):
    """Bloque 3 de la hoja Export (CAR_MNG_CABECERA_PARTE_DIARIO · 8 columnas exactas)."""

    fecha_inicio_periodo: date = Field(..., alias="Fecha Inicio Periodo")
    fecha_fin_periodo: date = Field(..., alias="Fecha Fin Periodo")
    id_legajo: str = Field(..., alias="Id Legajo")
    apellido_y_nombre: str = Field(..., alias="Apellido y Nombre")
    id_periodo: int = Field(default=1, alias="Id Periodo")
    fecha_de_inicio: date = Field(..., alias="Fecha de Inicio")
    puesto: str = Field(..., alias="Puesto")
    centro_de_coste: str = Field(..., alias="Centro de coste")

    model_config = {"populate_by_name": True}


class ExportMeta4Bloques(BaseModel):
    """Contenedor de los 3 bloques exactos de la hoja Export."""

    rol_tareas_job: RolTareasJob
    partes_diarios: list[FilaParteDiarioExport]
    cabecera: CabeceraParteDiarioExport


class ResumenVariables(BaseModel):
    """Totales agregados alineados a la tabla VARIABLES de ReciboNomina.html."""

    tiempo_de_viaje: float = 0.0
    traslado_temporario_20: float = 0.0
    traslado_temporario_10: float = 0.0
    horas_extras_50: float = 0.0
    horas_extras_nocturnas_50: float = 0.0
    horas_extras_nocturnas_100: float = 0.0
    horas_extras_100: float = 0.0
    feriado_nacional_pago: float = 0.0
    hs_franco_trabajado: float = 0.0
    vianda_desayuno: float = 0.0
    vianda_alm_cena: float = 0.0
    vianda_acta: float = 0.0
    adicional_por_zona_dias: float = 0.0
    desarraigo_dias: float = 0.0
    permanencia_dias: float = 0.0


class ErrorEstructuradoMotor(BaseModel):
    """Error estructurado devuelto por el motor LLM ante fallos de validación o de API."""

    tipo: str
    mensaje: str
    campos_fallidos: list[str] = Field(default_factory=list)
    detalle_tecnico: Optional[str] = None
