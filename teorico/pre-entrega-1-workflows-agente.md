# Workflows del Agente y Reglas de Negocio Parametrizables — Caso San Francisco Internacional

**Anexo Técnico de Diseño · Pre-Entrega 1 y Pre-Entrega 2 (Actualizado con Retrospectiva PO `14/12/2026`)**

| Campo | Detalle |
| --- | --- |
| **Empresa ficticia / Sistema destino** | San Francisco Internacional — **Meta4** (carga manual actual; `Export` 3 bloques / 23 columnas) |
| **Alcance del personal** | Personal de convenio y petrolero jerárquico (`Operario` y `Supervisor` full time). *Excluye Jefes y Gerentes.* |
| **Volumen operativo (Baseline real)** | **~400 partes/mes** en distrito piloto (**10 días hábiles × 10 hs = 100 hs/mes · 4 partes/h**) · **~700/mes** entre dos distritos |
| **Pipeline de salida (3 etapas Excel)** | (1) `Parte_Digitalizado` (`CargaDeParte`) → (2) `Export` (23 cols `CAR_MNG_PARTES_DIARIOS` + CSV) → (3) `Resumen_Variables` (`VARIABLES`) |
| **Documento fuente** | Formulario manuscrito ficticio `SFI-PD-001` (grilla `0–23` con cruces `X`, *Observaciones* y firmas) |

---

## 1. Vocabulario Exacto de Negocio y Reglas Confirmadas

1. **Etapa 1 — Pantalla de carga (`CargaDeParte` → `Salida`):**
   - Columnas: `Fecha`, `H. Inicio`, `H. Hasta`, `hs Trab`, `E 50`, `Fdo/FT` (`Feriado` | `Fco Trabajado`), `Franco` (`0` | `Franco Gozado`), `Desar/Perm` (`Desarraigo` | `Permanencia`), `Equipo`, `Viaje`, `Comentario`.
2. **Etapa 2 — Planilla `Export` (3 bloques exactos):**
   - `CAR_ROL_TAREAS_JOB`: `Código puesto`, `Id centro coste`.
   - `CAR_MNG_PARTES_DIARIOS` (23 columnas): `Fecha de Parte Diario`, `Horas Trabajadas`, `Horas extras al 50`, `Horas extras al 100`, `Horas Nocturnas`, `Horas Nocturna al 50`, `Horas Nocturna al 100`, `Horas Franco`, `Feriado Nacional`, `Dias de Franco`, `Franco Gozado`, `Id Rol de Tarea`, `Vianda Desayuno`, `Vianda Alm/Cena`, `Vianda Acta`, **`Adicional por Zona`**, **`Traslado`**, `Guardia Pasiva`, `Id Equipo`, `Id Yacimiento`, `Tiempo de Viaje`, `Id Cliente`, `Comentario`.
   - `CAR_MNG_CABECERA_PARTE_DIARIO` (8 columnas): `Fecha Inicio Periodo`, `Fecha Fin Periodo`, `Id Legajo`, `Apellido y Nombre`, `Id Periodo`, `Fecha de Inicio`, `Puesto`, `Centro de coste`.
3. **Etapa 3 — Resumen `VARIABLES` (`ReciboNomina`):**
   - Conceptos agregados: `Tiempo de Viaje`, `Traslado Temporario 20%`, `Traslado Temporario 10%`, `Horas Extras al 50%`, `Horas extras nocturnas al 50%`, `Horas Extras Nocturnas al 100%`, `Horas Extras al 100%`, `Feriado Nacional Pago`, `Hs Franco trabajado`, más `Viandas`, `Adicional por Zona`, `Desarraigo` y `Permanencia`.
4. **Reglas determinísticas base (parametrizadas en `ConfigReglasLiquidacion`):**
   - Franja diurna `08:00–20:00` (común) vs. nocturna `20:00–08:00` (bonificada).
   - Se restan `var_hs_basico = 8.0` implícitas del básico; el excedente pasa a extras al `50%` (`E 50` / `N. 50`).
   - **Feriados (`Feriado`):** pago doble (`100%` en `E 100` / `N. 100`) y `Feriado Nacional = 1.0`.
   - **Viandas:** `>= 8 hs` → `1` (`Vianda Alm/Cena`), `> 10 hs` → `2` (`Alm/Cena` + `Acta`), `Permanencia (7×7)` → `2.5` (`Alm/Cena` + `Acta` + `0.5 Vianda Desayuno`).
   - **Parámetros a calibrar con RRHH:** factores porcentuales exactos de `Desarraigo` y `Traslado Temporario 10% / 20%` quedan externalizados en `ConfigReglasLiquidacion`.

---

## 2. Diagrama del Pipeline End-to-End (Motor PE2 + Exportador 3 Hojas)

```mermaid
flowchart TD
  Start["Inicio: Parte SFI-PD-001 (400 partes/mes distrito piloto)"] --> Motor["src/motor.py: Entrada -> LLM (Gemma 4 local / Cloud) -> Salida"]
  Motor --> Val{"Valida Pydantic Salida?"}
  Val -->|"No"| Retry["Registrar campo fallido + 1 reintento"]
  Retry --> Val2{"Valida?"}
  Val2 -->|"No"| Err["Retornar ErrorEstructuradoMotor + alerta HITL"]
  Val -->|"Si"| Conf{"requiere_humano o confianza < 0.8?"}
  Val2 -->|"Si"| Conf
  Conf -->|"Si"| Hitl["Revision y aprobacion humana (Supervisor / Jefe de Area)"]
  Conf -->|"No"| Hitl
  Hitl -->|"Aprobado"| Det["Motor Deterministico Python (src/exporters/excel_exporter.py)"]
  Det --> H1["Hoja 1: Parte_Digitalizado (CargaDeParte)"]
  Det --> H2["Hoja 2: Export (3 bloques + 23 cols) + CSV"]
  Det --> H3["Hoja 3: Resumen_Variables (VARIABLES ReciboNomina)"]
```

---

## 3. Implementación Actual en el Repositorio

- **Contratos Pydantic v2:** [`src/contracts/parte_personal.py`](../src/contracts/parte_personal.py) (`Entrada`, `Salida`, `FilaCargaParte`, `ConfigReglasLiquidacion`, `ExportMeta4Bloques`, `FilaParteDiarioExport` [23 columnas], `CabeceraParteDiarioExport`, `ResumenVariables`, `ErrorEstructuradoMotor`).
- **Plantilla de prompt separada:** [`src/prompts/extraccion_parte.txt`](../src/prompts/extraccion_parte.txt).
- **Motor LLM PE2 (local `ai/gemma4` por defecto o API cloud):** [`src/motor.py`](../src/motor.py).
- **Exportador determinístico Excel 3 hojas + CSV:** [`src/exporters/excel_exporter.py`](../src/exporters/excel_exporter.py).
- **Evaluación 5 consultas PE2:** [`src/evaluar_pe2.py`](../src/evaluar_pe2.py).
