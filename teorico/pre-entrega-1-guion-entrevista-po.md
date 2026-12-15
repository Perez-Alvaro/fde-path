# Guion de Entrevista PO (30 min) — Caso San Francisco Internacional

**Proyecto Integrador · Pre-Entrega 1: Relevamiento y diseño del caso**

| Campo | Detalle |
| --- | --- |
| **Empresa / Operación** | San Francisco Internacional (empresa ficticia de servicios petroleros) — RRHH / Liquidación |
| **Soporte de entrada** | Parte Diario del Empleado manuscrito (`SFI-PD-001`) con grilla de 24 cruces horarias (`X`) |
| **Interfaz destino** | *Pantalla de Carga de Novedades para la Liquidación* (23 columnas, período del `16 al 15`, exportación a Excel) |
| **Interlocutor** | Product Owner (PO) del flujo de San Francisco Internacional (reunión domingo) |
| **Duración objetivo** | **30 minutos** (formato quirúrgico: omitir lo ya visible en las capturas) |
| **Entregable destino** | `FDE_PE1_Perez_Alvaro.pdf` (Pre-Entrega 1) |

---

## Lo que ya sabemos del material (no gastar tiempo preguntándolo)

Con las capturas de la interfaz y del formulario `SFI-PD-001`, ya está confirmado:
- **Cómo marca el empleado en papel:** no suma horas; marca **cruces `X` sobre la grilla horaria 0–23** (ej. 8 a 20 = 12 cruces = 12 hs) y escribe `FRANCO` atravesando la grilla en días libres.
- **Campos que suelen venir en blanco en papel:** `LEGAJO` y todo el bloque derecho *"Sujeto a validación por RRHH"* (`HS. Viaje`, `EQUIPO`, `ZONA`, `HORAS EXTRA`, `FRANCOS`, `T.T.`, `F.N.T.`).
- **Ciclo del período en el sistema:** va del **16 de un mes al 15 del mes siguiente** (`Fecha Inicio Periodo` → `Fecha Fin Periodo`), uniendo **2 partes quincenales en papel** por empleado.
- **Regla determinística base:** al total de horas trabajadas (`H. Tra`) se le restan **8 horas implícitas en el sueldo básico**; todo excedente pasa a extra (ej. `12 - 8 = 4` → `E 50 = 4`).
- **Las 23 columnas exactas de la grilla destino:** `Día`, `H. Tra`, `E 50`, `E 100`, `Noct.`, `N. 50`, `N. 100`, `H.F.T`, `F.N.T`, `D.F.T`, `F. Goz`, `Rol`, `Vianda Des/Mer`, `Vianda Alm/Cena`, `Vianda Acta`, `F.C.`, `T.T`, `Guardia P.`, `Eq.`, `Yac.`, `T. Viaje`, `Id Cliente`, `Comentario`.
- **Viandas en el sistema:** hay 3 columnas separadas (`Vianda Des/Mer`, `Vianda Alm/Cena`, `Vianda Acta`). En días trabajados de 12 hs se carga `1` en `Vianda Alm/Cena` y `1` en `Vianda Acta`; en `Franco Gozado` (`H. Tra = 0`, `F. Goz = 1`), las viandas quedan vacías.

---

## Bloque 1 · Sistema Destino, Flujo 16–15 y Roles RBAC (Min 0–5)

**Objetivo:** identificar el sistema de la *Pantalla de Carga*, confirmar si admite importación de archivos, validar quién hace la carga hoy (rúbrica) y definir los 2 roles RBAC.

*Trazabilidad PE1:* `1.1`, `1.2 (Req. 1, 2, 5)`, `2.1`, `2.3`.

1. **Nombre del sistema e importación:** "En la captura vemos la *Pantalla de Carga de Novedades para la Liquidación* con exportación a Excel y botones como `Rellena Partes a no Diagramado`. ¿Cómo se llama este sistema y hoy permite **importar** un Excel/CSV o API, o sí o sí hay que tipear fila por fila?"
2. **Operador real (blindaje de rúbrica 25%):** "¿Quién carga hoy esas ~30 filas por legajo en esa pantalla? ¿Vos participás de la validación o es un analista/liquidador de RRHH?" *(Si lo carga otra persona, validar por el Anexo C o 10 min de llamada).*
3. **Unión de los 2 partes (16 al 15):** "Al correr del 16 al 15 se juntan la 2da quincena de un mes y la 1ra del siguiente. ¿Las fotos de los partes llegan todas juntas al cierre o se cargan quincena por quincena? ¿Qué sectores entran además de Mantenimiento?"
4. **Firmas físicas y RBAC:** "En el papel hay firma de empleado, jefe directo y superior N2. ¿Qué debería ver y aprobar un referente/supervisor de sector vs. un analista de RRHH Liquidación (sin exponer sueldos ni datos sensibles al rol operativo)?"

---

## Bloque 2 · Cuello de Botella con Dato Cuantitativo y Baseline (Min 5–13)

**Objetivo:** obtener números reales (no opiniones) del trabajo entre el papel y la pantalla de 23 columnas, más su fuente verificable.

*Trazabilidad PE1:* `1.2 (Req. 6)`, `2.2 (Hallazgos)`, `2.4 (Cuello con dato)`, `4.1 (KPI de negocio)`.

1. **Volumen por cierre (16 al 15):** "¿Cuántos legajos/empleados procesan por período y cuántos partes `SFI-PD-001` representan (normalmente 2 por persona)?"
2. **Tiempo real (Baseline):** "¿Cuántos minutos promedio lleva contar las cruces `X`, deducir horas/viandas y tipear las ~30 filas × 23 columnas de un legajo en la pantalla? ¿Cuántas horas o días totales demanda cada cierre mensual?"
3. **Cuello de botella exacto + dato:** "Entre leer cruces `X` tachadas/dudosas, buscar códigos con la lupa (`Id Legajo`, `Eq.`, `Yac.`) y calcular las reglas de convenio, ¿qué paso concentra más demora o retrabajo y qué dato numérico lo respalda?"
4. **Errores y reliquidaciones:** "¿Qué porcentaje aproximado de partes llegan con `LEGAJO` vacío, sin alguna firma o con cruces ilegibles? ¿Cuántos reclamos o reliquidaciones suelen aparecer por errores de carga?"
5. **Fuente verificable del dato:** "¿De qué registro sale ese número (planilla de seguimiento de cierre, correos/tickets de reclamo, registro horario del área)?"

---

## Bloque 3 · Reglas Exactas (RAG), Maestros Faltantes y HITL (Min 13–21)

**Objetivo:** identificar el marco normativo (PE-3), cerrar las reglas que transforman `X` en las 23 columnas y fijar el punto de aprobación humana (PE-4).

*Trazabilidad PE1:* `1.2 (Req. 3, 4)`, `2.2`, `3 (HU-01, HU-02 + 3 criterios Sí/No)`, `4.1 (KPI técnico)`.

1. **Documento marco (PE-3):** "¿Qué documento (CCT o instructivo interno de RRHH) define exactamente cuándo corresponde `Vianda Des/Mer`, `Vianda Alm/Cena` y `Vianda Acta`, y cuándo se usa `E 50`, `E 100`, `Noct.`, `N. 50`, `N. 100`, `H.F.T`, `D.F.T`, `F.N.T` y `Guardia P.`?"
2. **Excepciones a `H. Tra - 8 hs`:** "Vimos la regla base de restar 8 hs implícitas del básico (`12 - 8 = 4` en `E 50`). ¿Cuándo cambia esa regla (sábados después de las 13 hs, domingos, feriados, jornada nocturna, `CONVENIO_BASE` vs. `JERARQUICO`)?"
3. **Maestros que faltan en el papel:** "En el papel suele faltar `LEGAJO`, `Rol`, `Centro de Costo`, `Eq.`, `Yac.` e `Id Cliente`. ¿De qué tabla o maestro los saca hoy el liquidador antes de cargar la pantalla?"
4. **Punto de aprobación humana HITL (PE-4):** "Si el asistente genera un borrador pre-calculado con las 23 columnas (o un Excel/lote listo para revisar/importar), ¿qué debe validar y aprobar obligatoriamente RRHH antes de confirmar el período en el sistema?"
5. **Casos grises y firmas faltantes:** "¿Qué debe hacer si falta la firma del jefe directo/superior N2, si hay cruces `X` tachadas o si un mismo día mezcla viaje (`T. Viaje`) y trabajo?"
6. **Antecedente con consultora:** "¿Por qué quedó pendiente el proyecto que iniciaron con la consultora? ¿Intentaron app, OCR o integración directa al sistema?"

---

## Bloque 4 · Alternativas, Riesgos y Anonimización (Min 21–26)

**Objetivo:** validar la Matriz Valor vs. Viabilidad (3 alternativas), relevar 3 riesgos reales, confirmar anonimización y fijar alcance de 10 semanas.

*Trazabilidad PE1:* `1.2 (Req. 7, 8)`, `5.1`, `5.2`, `5.3`, `5.4`.

1. **Descarte de Alternativa 1 (App móvil sin papel):** "Confirmemos: ¿por qué reemplazar el `SFI-PD-001` por una app en campo no es viable en 10 semanas (resistencia operativa y validez de las firmas físicas)?"
2. **Validación de Alternativa 2 (IA multimodal + RAG + cálculo determinístico + HITL):** "Manteniendo el papel firmado, que la IA lea la grilla `X`, consulte el marco normativo y entregue el borrador de 23 columnas para aprobación de RRHH, ¿resuelve el cuello sin fricción cultural?"
3. **Descarte de Alternativa 3 (OCR clásico / macro Excel):** "Un OCR rígido fallaría contando cruces `X`, texto `FRANCO` atravesado y reglas condicionales de viandas/nocturnas, ¿coincidís?"
4. **Privacidad (Req. 7):** "Para el piloto de 10 semanas, ¿trabajamos con muestras anonimizadas (tapando nombres, legajos reales y firmas) y legajos sintéticos?"
5. **3 Riesgos y recorte 10 semanas:** "¿Con qué 1 o 2 sectores/convenios conviene arrancar el MVP y cuáles son los 3 mayores riesgos operativos o técnicos que ves?"

---

## Bloque 5 · Cierre y Solicitud de Insumos (Min 26–30)

1. **Instructivo/CCT:** documento o extracto donde figuran reglas de viandas (`Des/Mer`, `Alm/Cena`, `Acta`) y recargos horarios.
2. **Formato de salida/importación:** confirmación de si el sistema permite importar Excel/CSV (y plantilla de ejemplo vacía con columnas).
3. **Muestras difíciles anonimizadas:** 2–3 partes `SFI-PD-001` sin datos personales reales que incluyan turno nocturno, feriado o `Guardia P.`.
4. **Datos faltantes de RRHH:** si algún número o regla queda pendiente, enviar hoy mismo la consulta del **Anexo C**.

---

## Anexo A · Hoja de Captura en Vivo

*Checklist — No cortar sin estos 7 datos: (1) Nombre del sistema e importación/manual, (2) Operador real + pasos AS-IS <=8, (3) Legajos/partes por ciclo 16–15 + tiempo real + fuente, (4) >=3 hallazgos, (5) Documento marco de viandas y horas, (6) Excepciones a `H. Tra - 8 hs` + punto HITL, (7) Confirmación de muestras anonimizadas y recorte 10 sem.*

| Dato requerido para PE1 | Respuesta / Valor relevado | Fuente / Evidencia |
| --- | --- | --- |
| **Nombre del sistema destino y si importa CSV/Excel** | Meta4 (enlatado de Data Entry RRHH); soporta importación CSV | [Reunión PO / RRHH 06/12/2026] |
| **Operador real que carga hoy + rol entrevistado** | Entrevistado: Gerente de Mantenimiento · Operación: Operario → Supervisor/Jefe de Área → Data Entry (RRHH) | [Reunión PO / RRHH 06/12/2026] |
| **Volumen por período (16–15) y partes por legajo** | 500 legajos cada 15 días (personal convenio / petrolero jerárquico; Jefes/Gerentes sistema aparte) | [Respuesta RRHH 06/12/2026] |
| **Tiempo actual (min/legajo y hs/cierre 16–15)** | [Medición cronometrada pendiente sobre muestra en PE-2 sobre base de 500 legajos/quincena] | [A medir en PE-2] |
| **% partes con error, sin legajo, ilegibles o sin firma** | Error manual en papel mínimo: 1%–2% · Gran error predominante en carga manual de Data Entry | [Respuesta RRHH 06/12/2026] |
| **Cuello de botella principal + dato cuantitativo** | Data Entry (Meta4): 500 legajos/15 días a mano; retrocesos ante faltantes (copia registro previo) | [Reunión PO / RRHH 06/12/2026] |
| **Documento marco (CCT / instructivo de viandas y hs)** | Convenio Petrolero Jerárquico + reglas internas (08–20/20–08, feriados 100%, 7×7 permanencia, viandas) | [Para PE-3] |
| **Excepciones a `H. Tra - 8 hs` y origen de maestros** | Nocturnas 20–08 bonificadas; feriados 100% doble; diagramas 14×7/10×5/8×4 vs 7×7 permanencia; variables simulables | [Motor determinístico] |
| **Punto exacto de aprobación humana (HITL)** | Supervisor (para operarios) o Jefe de Área (para supervisores); Data Entry solo carga/importa | [Para PE-4] |
| **Roles RBAC (Rol 1 vs. Rol 2)** | Rol 1: Supervisor / Jefe de Área (aprueba su equipo) · Rol 2: Data Entry RRHH (importa CSV Meta4) | [Para HU-01 / HU-02] |
| **3 Riesgos y razones de descarte (App / OCR rígido)** | App bloqueada por firmas/cultura (resistencia operativa al cambio); OCR rígido falla en cruces X y tag "permanencia" libre | [Para Sección 5] |

---

## Anexo B · Contrato de Datos Tentativo Actualizado (`Pydantic`)

### Campos a validar frente a la interfaz real de 23 columnas

| Componente del contrato | Qué confirmar con el PO / RRHH | Impacto en diseño |
| --- | --- | --- |
| `PeriodoLiquidacionContrato` | Ciclo `16 al 15` (une 2 partes `SFI-PD-001`), `rol_codigo`, `centro_costo` y `sistema_destino`. | Unidad de procesamiento |
| `RegistroDiario` (horas) | Confirmar `H. Tra`, `E 50`, `E 100`, `Noct.`, `N. 50`, `N. 100`, `H.F.T`, `T. Viaje` y excepciones a `H. Tra - 8`. | Motor determinístico |
| `RegistroDiario` (flags/francos) | Confirmar `F.N.T`, `D.F.T`, `F. Goz`, `F.C.`, `T.T` y `Guardia P.` (si es booleano, horas o monto). | Normalización de novedades |
| `RegistroDiario` (3 viandas) | Confirmar reglas de `vianda_des_mer`, `vianda_alm_cena` y `vianda_acta` (cantidades 0/1 o >1). | Reglas RAG + validación |
| Maestros (`Eq.`, `Yac.`, `Id Cliente`) | Confirmar de dónde se obtienen cuando el parte manuscrito llega sin esos códigos. | Lookup maestro / alertas |
| `firma_*` y `validado_rrhh` | Confirmar si falta de firma de jefe directo o superior N2 bloquea la exportación/carga al sistema. | Regla HITL (PE-4) |
| `RagChunkContrato` | Confirmar metadatos clave de búsqueda (`legajo`, `periodo_16_15`, `sector`, `convenio`). | Filtros RAG (PE-3) |

### Código Python de referencia actualizado (Pydantic v2)

```python
from datetime import date
from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class ConvenioTipo(str, Enum):
    BASE = "CONVENIO_BASE"
    JERARQUICO = "JERARQUICO"


class RegistroDiario(BaseModel):
    fecha: date = Field(..., description="Fecha exacta dentro del período 16 al 15")
    estado_jornada: str = Field(..., min_length=1, description="TRABAJADO, FRANCO_GOZADO, VIAJE, GUARDIA, FERIADO")
    horas_trabajadas_total: float = Field(default=0.0, ge=0, le=24, description="Columna H. Tra (cruces X en grilla)")
    horas_extra_50: float = Field(default=0.0, ge=0, le=24, description="Columna E 50 (ej: H. Tra - 8 hs)")
    horas_extra_100: float = Field(default=0.0, ge=0, le=24, description="Columna E 100")
    horas_nocturnas_normales: float = Field(default=0.0, ge=0, le=24, description="Columna Noct.")
    horas_nocturnas_50: float = Field(default=0.0, ge=0, le=24, description="Columna N. 50")
    horas_nocturnas_100: float = Field(default=0.0, ge=0, le=24, description="Columna N. 100")
    horas_franco_trabajado: float = Field(default=0.0, ge=0, le=24, description="Columna H.F.T")
    es_feriado_trabajado: bool = Field(default=False, description="Columna F.N.T")
    es_dia_franco_trabajado: bool = Field(default=False, description="Columna D.F.T")
    es_franco_gozado: bool = Field(default=False, description="Columna F. Goz")
    es_franco_compensatorio: bool = Field(default=False, description="Columna F.C.")
    traslado_transitorio: bool = Field(default=False, description="Columna T.T")
    guardia_pasiva: float = Field(default=0.0, ge=0, description="Columna Guardia P. (confirmar unidad con RRHH)")
    vianda_des_mer: int = Field(default=0, ge=0, le=2, description="Columna Vianda Des/Mer")
    vianda_alm_cena: int = Field(default=0, ge=0, le=2, description="Columna Vianda Alm/Cena")
    vianda_acta: int = Field(default=0, ge=0, le=2, description="Columna Vianda Acta")
    rol_codigo: Optional[str] = Field(default=None, description="Columna Rol (ej: MEC)")
    equipo_codigo: Optional[str] = Field(default=None, description="Columna Eq. (ej: 101)")
    yacimiento_codigo: Optional[str] = Field(default=None, description="Columna Yac. (ej: 000)")
    horas_viaje: float = Field(default=0.0, ge=0, le=24, description="Columna T. Viaje")
    id_cliente: Optional[str] = Field(default=None, description="Columna Id Cliente")
    comentario: Optional[str] = Field(default=None, description="Columna Comentario (ej: Franco Gozado)")


class PeriodoLiquidacionContrato(BaseModel):
    documento_id: str = Field(..., description="Identificador sintético del lote (2 partes quincenales)")
    formulario_codigo: str = Field(default="SFI-PD-001")
    empresa_o_base: str = Field(default="SAN FRANCISCO")
    id_legajo_sintetico: str = Field(..., pattern=r"^\d{3,6}$", description="Legajo anonimizado")
    rol_codigo: Optional[str] = Field(default=None, description="Maestro Rol en Pantalla de Carga")
    centro_costo: Optional[str] = Field(default=None, description="Maestro Centro de Costo")
    sector: str = Field(..., description="Ej: Mantenimiento, Mto. Electrico, Soldadura")
    convenio: ConvenioTipo
    fecha_inicio_periodo: date = Field(..., description="Día 16 del mes N")
    fecha_fin_periodo: date = Field(..., description="Día 15 del mes N+1")
    firma_empleado: bool = Field(default=True)
    firma_jefe_directo: bool = Field(default=False)
    firma_superior_n2: bool = Field(default=False)
    validado_rrhh: bool = Field(default=False)
    registros_diarios: list[RegistroDiario] = Field(default_factory=list)

    @field_validator("registros_diarios")
    @classmethod
    def validar_rango_periodo(cls, registros: list[RegistroDiario], info):
        ini = info.data.get("fecha_inicio_periodo")
        fin = info.data.get("fecha_fin_periodo")
        if ini and fin:
            for r in registros:
                if not (ini <= r.fecha <= fin):
                    raise ValueError(f"Fecha {r.fecha} fuera del período {ini}..{fin}")
        return registros


class RagChunkContrato(BaseModel):
    """Unidad lista para indexar normativa de convenio/viandas e historial anonimizado."""
    chunk_id: str
    content: str = Field(..., min_length=10)
    metadata: dict[str, str | int | float | bool]
    source_type: Literal["normativa_convenio", "regla_viandas", "glosario_abreviaturas", "parte_resumen"] = "normativa_convenio"
```

---

## Anexo C · Consulta Rápida Asíncrona para RRHH (Respuestas Recibidas `06/12/2026`)

*Respuestas reales registradas junto al relevamiento para volcar a la Pre-Entrega 1 y a los Workflows del Agente:*

1. **Sistema destino:** Meta4 (enlatado de Data Entry con RRHH). Soporta importación **CSV**.
2. **Volumen y tiempos:** cada 15 días cargan **500 legajos**.
3. **Errores / retrabajo y fuente:** el error manual en el parte es mínimo (**1%–2%**); el gran error predomina en el Data Entry que carga mal en el sistema.
4. **Reglas de viandas y horas:** `8 hs` → **1 vianda**; `12 hs` o `> 10 hs` → **2 viandas**. Diagramas `14×7`, `10×5`, `8×4`; quienes tienen tag `"permanencia"` trabajan `7×7` y cobran un bonificado exclusivo (pudiendo figurar 12 hs y `"permanencia"` en *Observaciones*). Franja `08–20 hs` diurna común vs. `20–08 hs` nocturna con bonificación (acumulable con permanencia). Feriados trabajados se cobran doble (`100%`). Permanencia cobra `2 viandas + ½ vianda` (`Des/Mer` = media vianda). Parametrizar bonificaciones en variables para simular escenarios.
5. **Datos que faltan en el papel:** por falta de retroalimentación, Data Entry copia el registro anterior (horas y datos); ante horas extra no contempladas por falta de registro, el empleado debe notificar y argumentar ante RRHH o no se rectifican.
6. **Roles y alcance:** **Operario** carga al **Supervisor**; **Data Entry** lee y registra en Meta4; **Supervisor** (también full time con viandas/bonos) revisa/aprueba novedades y su propio parte lo revisa el **Jefe de Área** antes de RRHH. Jefes y Gerentes usan un sistema aparte (este flujo aplica a convenio jerárquico / personal petrolero jerárquico).

---

## Anexo D · Retrospectiva PO y Artefactos de Negocio (`14/12/2026`)

*Actualización confirmada tras revisar las pantallas HTML reales de carga/variables y el formato `Export` (manteniendo anonimidad total con datos ficticios de San Francisco Internacional):*

1. **Volumen y tiempos medidos reales:** en el distrito piloto procesan **~400 partes/mes** (**~700 partes/mes** entre los dos distritos operativos), demandando **10 días hábiles × 10 hs efectivas = 100 hs-hombre/mes** (**4 partes/hora = 15 min/parte**).
2. **Estado real de integración con Meta4:** Data Entry carga **manualmente** en el sistema; el archivo `Export` proviene de exportar *desde* el sistema hacia Excel, no de importación directa habilitada hoy. Involucrar a TI queda como etapa posterior una vez validado el piloto en Excel.
3. **Objetivo en 3 etapas Excel (`.xlsx` de 3 hojas + CSV):**
   - **Etapa 1 (`Parte_Digitalizado`):** transcribir el parte manuscrito `SFI-PD-001` al formato digital de pantalla (`Fecha`, `H. Inicio`, `H. Hasta`, `hs Trab`, `E 50`, `Fdo/FT`: `Feriado` | `Fco Trabajado`, `Franco`: `0` | `Franco Gozado`, `Desar/Perm`: `Desarraigo` | `Permanencia`, `Equipo`, `Viaje`, `Comentario`).
   - **Etapa 2 (`Export` 23 cols + CSV):** agrupar en los 3 bloques exactos (`CAR_ROL_TAREAS_JOB`, `CAR_MNG_PARTES_DIARIOS` con col. 16 `Adicional por Zona` y col. 17 `Traslado`, y `CAR_MNG_CABECERA_PARTE_DIARIO`).
   - **Etapa 3 (`Resumen_Variables`):** consolidar totales bajo el vocabulario de `VARIABLES` (`Tiempo de Viaje`, `Traslado Temporario 20%`, `Traslado Temporario 10%`, `Horas Extras al 50%`, `Horas extras nocturnas al 50%`, `Horas Extras Nocturnas al 100%`, `Horas Extras al 100%`, `Feriado Nacional Pago`, `Hs Franco trabajado`).
