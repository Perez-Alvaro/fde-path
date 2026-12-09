# Workflows del Agente y Reglas de Negocio Parametrizables — Caso San Francisco Internacional

**Anexo Técnico de Diseño · Pre-Entrega 1 (Derivado de Entrevista Real `06/12/2026`)**

| Campo | Detalle |
| --- | --- |
| **Empresa / Sistema destino** | San Francisco Internacional — **Meta4** (enlatado de RRHH con soporte **CSV** de 23 columnas) |
| **Alcance del personal** | Personal de convenio y petrolero jerárquico (`Operario` y `Supervisor` full time). *Excluye Jefes y Gerentes (sistema aparte).* |
| **Volumen operativo** | **500 legajos cada 15 días** (`1%–2%` error en parte manual vs. error predominante en Data Entry) |
| **Documento fuente** | Formulario manuscrito `SFI-PD-001` (grilla `0–23` con cruces `X`, *Observaciones* y firmas) |

---

## 1. Reglas de Negocio Confirmadas (Entrevista `06/12/2026`)

1. **Franjas horarias:** `08:00 a 20:00 hs` se liquida como hora diurna (pago común); `20:00 a 08:00 hs` corresponde a hora nocturna con bonificación (`var_bonif_nocturna`).
2. **Horas base y extras:** al total de horas trabajadas (`H. Tra`) se le restan `var_hs_basico = 8` implícitas en el sueldo básico; el excedente pasa a horas extra (`E 50` / `E 100` / `N. 50` / `N. 100`).
3. **Feriados trabajados:** todo el personal que trabaja un día feriado cobra **doble** (`100%` — ej. `12 hs` al `100%`).
4. **Diagramas y regla exclusiva de Permanencia (`7×7`):**
   - Diagramas habituales: `14×7`, `10×5`, `8×4` (y supervisores full time).
   - **Permanencia (`7×7`):** el bonificado de permanencia se paga **exclusivamente** a quienes tienen diagrama `7×7` o el tag `"permanencia"` escrito manualmente en *Observaciones* (incluso cuando cargan 12 hs). Es **acumulable** con horas nocturnas.
5. **Regla de viandas:**
   - Jornada de `8 hs` → **1 vianda**.
   - Jornada de `12 hs` o `> 10 hs` → **2 viandas**.
   - Desayuno/Merienda (`Vianda Des/Mer`) equivale a **media vianda (`0.5`)**.
   - **Permanencia (`7×7`):** siempre cobra **2 viandas + ½ vianda (`2.5`)**.
6. **Cadena de aprobación (HITL) y RBAC:**
   - **Operario:** carga el parte y lo revisa/aprueba su **Supervisor**.
   - **Supervisor (full time):** también presenta parte (con viandas/bonificaciones) y lo revisa/aprueba el **Jefe de Área** antes de enviarlo a RRHH.
   - **Data Entry (RRHH):** recibe partes aprobados e importa el **CSV en Meta4**.
7. **Política ante faltantes y reclamos:**
   - Hoy, ante faltantes, Data Entry copia el registro anterior por falta de retroalimentación → el agente **solo sugiere** en alerta bloqueante y exige validación HITL (nunca copia a ciegas).
   - Si faltaron horas extra no documentadas, el empleado debe contactar a RRHH con argumento/respaldo; sin argumento válido, no se rectifican.
8. **Parametrización para simulaciones:** los valores de bonificaciones y umbrales de viandas deben externalizarse en variables configurables para modificar valores a futuro y simular escenarios.

---

## 2. Diagramas de Flujo de los Workflows del Agente

### Workflow 1 · Orquestación End-to-End (Ingesta → Reglas → HITL → CSV Meta4)

```mermaid
flowchart TD
  Start["Inicio: Recepcion de partes SFI-PD-001 (500 legajos / 15 dias)"] --> Scope{"Pertenece a Convenio / Petrolero Jerarquico?"}
  Scope -->|"No (Jefe / Gerente)"| Out["Descartar: Sistema aparte fuera de alcance"]
  Scope -->|"Si"| Vision["Agente Vision / Multimodal: Lee grilla X, FRANCO, firmas y Observaciones"]
  Vision --> CheckData{"Datos completos y confianza alta?"}
  CheckData -->|"Faltan campos o baja confianza"| Fallback["Workflow 4: Sugerir desde historial previo + alerta (NO copiar a ciegas)"]
  CheckData -->|"OK"| Rules["Workflow 2 (Horas/Feriados/Noct) + Workflow 3 (Viandas/Permanencia 7x7)"]
  Fallback --> Rules
  Rules --> Calc["Motor Deterministico (Pydantic + Variables Configurables)"]
  Calc --> Route{"Quien es el titular del parte?"}
  Route -->|"Operario"| HitlSup["HITL: Revision y aprobacion del Supervisor"]
  Route -->|"Supervisor (full time)"| HitlJefe["HITL: Revision y aprobacion del Jefe de Area"]
  HitlSup --> Decision{"Aprobado?"}
  HitlJefe --> Decision
  Decision -->|"Corrige / Rechaza"| Edit["Correccion humana registrada en log de auditoria"]
  Edit --> Calc
  Decision -->|"Aprobado"| Csv["Generar CSV validado (23 columnas) compatible con Meta4"]
  Csv --> DataEntry["Data Entry RRHH: Importacion CSV en Meta4 + control final"]
  DataEntry --> Obs["Observabilidad: Trazabilidad de citas RAG, diffs y metricas"]
```

---

### Workflow 2 · Reglas de Horarios, Feriados y Recargos (Motor Determinístico Parametrizable)

```mermaid
flowchart TD
  Day["Registro Diario (grilla 0-23 hs + calendario)"] --> IsFranco{"Texto FRANCO o 0 cruces X?"}
  IsFranco -->|"Si"| Franco["H. Tra = 0 | F. Goz = 1 | Comentario: Franco Gozado"]
  IsFranco -->|"No"| IsFeriado{"Dia Feriado trabajado (F.N.T)?"}
  IsFeriado -->|"Si (todos por igual)"| Feriado["Pago doble: 100% de hs trabajadas (ej. 12 hs al 100%) | F.N.T = True"]
  IsFeriado -->|"No (dia normal)"| Split["Separar cruces por franja horaria"]
  Split --> Diurna["Franja Diurna (08:00 a 20:00): Pago comun"]
  Split --> Nocturna["Franja Nocturna (20:00 a 08:00): Bonificacion nocturna (var_bonif_nocturna)"]
  Diurna --> Base["Restar hs basico implicito (var_hs_basico = 8)"]
  Nocturna --> Base
  Base --> Excedente{"Total H. Tra > var_hs_basico?"}
  Excedente -->|"No"| SinExtra["Sin extras: H. Tra <= 8 | Recargo nocturno si hubo 20-08 hs"]
  Excedente -->|"Si"| ConExtra["Excedente a E 50 / N. 50 (o E 100 / N. 100 segun regla CCT)"]
```

---

### Workflow 3 · Viandas, Diagramas y Regla de "Permanencia" (`7×7` + Observaciones)

```mermaid
flowchart TD
  Input["Dia trabajado + Diagrama + Observaciones + Config Variables"] --> IsFranco{"Es Franco Gozado?"}
  IsFranco -->|"Si"| V0["0 viandas (Des/Mer = 0, Alm/Cena = 0, Acta = 0)"]
  IsFranco -->|"No"| CheckPerm{"Diagrama 7x7 o tag permanencia en Observaciones?"}
  CheckPerm -->|"Si (Permanencia 7x7)"| Perm["Activar var_bonif_permanencia (exclusiva 7x7, acumulable con nocturnas)"]
  Perm --> VPerm["Asignar 2 viandas + 0.5 vianda Des/Mer = 2.5 viandas (var_vianda_media)"]
  CheckPerm -->|"No (14x7, 10x5, 8x4 o Supervisor full time)"| CheckHrs{"Horas trabajadas (H. Tra)?"}
  CheckHrs -->|"8 hs"| V1["Asignar 1 vianda (var_viandas_8h = 1)"]
  CheckHrs -->|"> 10 hs o 12 hs"| V2["Asignar 2 viandas (var_viandas_12h = 2) + 0.5 si aplica Des/Mer"]
  VPerm --> Sim["Parametros externalizados: permite modificar valores y simular escenarios"]
  V1 --> Sim
  V2 --> Sim
```

---

### Workflow 4 · Excepciones, Datos Faltantes y Política de Rectificación (Anti-Copia a Ciegas)

```mermaid
flowchart TD
  Exc["Deteccion de excepcion en ingesta o post-cierre"] --> Tipo{"Tipo de excepcion?"}
  Tipo -->|"Falta Legajo / Eq / Yac / Horas"| Hist["Consultar registro quincenal anterior en base historica"]
  Hist --> Draft["Pre-llenar SOLO como sugerencia en alerta (bloquea exportacion CSV)"]
  Draft --> NotifySup["Notificar a Supervisor / Jefe de Area para validar o corregir"]
  Tipo -->|"Cruces X tachadas o baja confianza visual"| FlagVis["Resaltar recorte de imagen + fila bloqueada para HITL"]
  FlagVis --> NotifySup
  Tipo -->|"Falta firma fisica obligatoria"| FlagSig["Bloquear aprobacion hasta firma o confirmacion digital del Jefe"]
  FlagSig --> NotifySup
  Tipo -->|"Reclamo post-cierre por hs extra no documentadas"| Claim["Abrir caso de excepcion en RRHH"]
  Claim --> HasArg{"Empleado presenta argumento / respaldo valido?"}
  HasArg -->|"Si"| Rectify["Aprobar rectificacion + registrar motivo en auditoria"]
  HasArg -->|"No"| Reject["No rectificar horas trabajadas (segun politica RRHH)"]
```

---

## 3. Variables Parametrizables para Simulación (`ConfigReglasLiquidacion`)

| Variable | Valor base actual | Descripción | Uso en simulación |
| --- | --- | --- | --- |
| `var_hs_basico` | `8.0` | Horas implícitas en sueldo básico diario. | Evaluar impacto de cambios de jornada base. |
| `var_franja_diurna` | `08:00–20:00` | Rango de horas de pago común. | Simular corrimiento de bandas horarias. |
| `var_franja_nocturna` | `20:00–08:00` | Rango con bonificación nocturna. | Ajustar recargos nocturnos acumulables. |
| `var_bonif_nocturna` | `[Valor / % CCT]` | Multiplicador o monto fijo por hora nocturna. | Simular costo laboral por turno noche. |
| `var_bonif_permanencia` | `[Valor / % CCT]` | Bono exclusivo para diagrama `7×7` / tag `"permanencia"`. | Simular impacto de bonificación de permanencia. |
| `var_mult_feriado` | `2.0` (`100%`) | Multiplicador para días feriados trabajados. | Parametrizado para auditoría normativa. |
| `var_viandas_8h` | `1.0` | Viandas asignadas con `8 hs` trabajadas. | Simular ajustes en cantidad de viandas. |
| `var_viandas_12h` | `2.0` | Viandas asignadas con `>10 hs` o `12 hs` trabajadas. | Simular costos de vianda en jornadas extendidas. |
| `var_vianda_media` | `0.5` | Valor de `Vianda Des/Mer` (media vianda). | Base para cálculo `2 + 0.5 = 2.5` en permanencia. |

---

## 4. Contrato de Datos Actualizado (`Pydantic` v3 — Reglas + Simulación + Meta4 CSV)

```python
from datetime import date
from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class ConvenioTipo(str, Enum):
    BASE = "CONVENIO_BASE"
    JERARQUICO = "JERARQUICO"


class DiagramaTrabajo(str, Enum):
    D14X7 = "14x7"
    D10X5 = "10x5"
    D8X4 = "8x4"
    D7X7_PERMANENCIA = "7x7_PERMANENCIA"
    FULL_TIME_SUPERVISOR = "FULL_TIME_SUPERVISOR"


class RolTitular(str, Enum):
    OPERARIO = "OPERARIO"
    SUPERVISOR = "SUPERVISOR"


class AprobadorHITL(str, Enum):
    SUPERVISOR = "SUPERVISOR"
    JEFE_AREA = "JEFE_AREA"


class ConfigReglasLiquidacion(BaseModel):
    """Variables externalizadas para recalcular y simular escenarios sin cambiar código."""
    hs_basico_implicito: float = Field(default=8.0, ge=0, le=12)
    hora_inicio_diurna: int = Field(default=8, ge=0, le=23)
    hora_fin_diurna: int = Field(default=20, ge=0, le=23)
    bonif_nocturna_factor: float = Field(default=1.0, ge=0, description="Variable editable de bonificación nocturna")
    bonif_permanencia_valor: float = Field(default=1.0, ge=0, description="Variable editable exclusiva 7x7 permanencia")
    multiplicador_feriado: float = Field(default=2.0, ge=1.0, description="Pago doble = 100%")
    viandas_jornada_8h: int = Field(default=1, ge=0)
    viandas_jornada_mas_10h: int = Field(default=2, ge=0)
    vianda_des_mer_unidad: float = Field(default=0.5, ge=0, le=1.0)


class RegistroDiario(BaseModel):
    fecha: date
    estado_jornada: str = Field(..., min_length=1, description="TRABAJADO, FRANCO_GOZADO, VIAJE, FERIADO")
    horas_trabajadas_total: float = Field(default=0.0, ge=0, le=24)
    horas_diurnas_08_20: float = Field(default=0.0, ge=0, le=12)
    horas_nocturnas_20_08: float = Field(default=0.0, ge=0, le=12)
    horas_extra_50: float = Field(default=0.0, ge=0, le=24)
    horas_extra_100: float = Field(default=0.0, ge=0, le=24)
    horas_nocturnas_50: float = Field(default=0.0, ge=0, le=24)
    horas_nocturnas_100: float = Field(default=0.0, ge=0, le=24)
    horas_franco_trabajado: float = Field(default=0.0, ge=0, le=24)
    es_feriado_trabajado: bool = Field(default=False, description="Si True, 100% pago doble para todos")
    es_dia_franco_trabajado: bool = Field(default=False)
    es_franco_gozado: bool = Field(default=False)
    es_franco_compensatorio: bool = Field(default=False)
    traslado_transitorio: bool = Field(default=False)
    guardia_pasiva: float = Field(default=0.0, ge=0)
    es_permanencia: bool = Field(default=False, description="True si diagrama 7x7 o tag 'permanencia' en Observaciones")
    aplica_bonif_permanencia: bool = Field(default=False, description="Acumulable con horas nocturnas")
    vianda_des_mer: float = Field(default=0.0, ge=0, le=1.0, description="0.5 = media vianda")
    vianda_alm_cena: int = Field(default=0, ge=0, le=2)
    vianda_acta: int = Field(default=0, ge=0, le=2)
    rol_codigo: Optional[str] = None
    equipo_codigo: Optional[str] = None
    yacimiento_codigo: Optional[str] = None
    horas_viaje: float = Field(default=0.0, ge=0, le=24)
    id_cliente: Optional[str] = None
    comentario: Optional[str] = None
    sugerido_desde_historial: bool = Field(default=False, description="True si falta dato y requiere alerta HITL")


class PeriodoLiquidacionContrato(BaseModel):
    documento_id: str
    formulario_codigo: str = Field(default="SFI-PD-001")
    sistema_destino: str = Field(default="META4_CSV")
    id_legajo_sintetico: str = Field(..., pattern=r"^\d{3,6}$")
    titular_rol: RolTitular
    diagrama: DiagramaTrabajo
    convenio: ConvenioTipo
    aprobador_requerido: AprobadorHITL
    aprobado_hitl: bool = Field(default=False)
    fecha_inicio_periodo: date
    fecha_fin_periodo: date
    registros_diarios: list[RegistroDiario] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_reglas_de_negocio(self):
        esperado = AprobadorHITL.JEFE_AREA if self.titular_rol == RolTitular.SUPERVISOR else AprobadorHITL.SUPERVISOR
        if self.aprobador_requerido != esperado:
            raise ValueError(f"Titular {self.titular_rol} requiere aprobación de {esperado}")
        for r in self.registros_diarios:
            if r.aplica_bonif_permanencia and self.diagrama != DiagramaTrabajo.D7X7_PERMANENCIA and not r.es_permanencia:
                raise ValueError("Bonificación de permanencia exclusiva para diagrama 7x7 o tag permanencia")
        return self
```
