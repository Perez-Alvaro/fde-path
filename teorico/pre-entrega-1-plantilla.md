# Pre-Entrega 1: Ficha de diseño del caso

**Empresa de Servicios Petroleros — RRHH / Mantenimiento** · Partes Diarios (`Meta4` / Excel 3 hojas) · **Perez, Álvaro** · `14/12/2026`

---

## 1. El caso

### 1.1 Descripción del caso

- **Proceso:** Digitalizar partes diarios manuscritos (`SFI-PD-001`) hacia un flujo de **3 etapas en Excel** (`Parte_Digitalizado` → planilla de 23 columnas `CAR_MNG_PARTES_DIARIOS` → resumen `VARIABLES`) y CSV validado (`16 al 15`).
- **Empresa:** Empresa de Servicios Petroleros — RRHH / Mantenimiento (personal de convenio y petrolero jerárquico; Jefes y Gerentes operan en un sistema aparte).
- **Quién lo hace hoy:** **Operario → Supervisor / Jefe de Área → Data Entry (RRHH)** cargando manualmente en Meta4 (el sistema solo exporta planillas `Export`; hoy no hay carga masiva sin TI).
- **Problema actual:** El papel solo tiene **1%–2%** de error de origen, pero Data Entry tipea a mano **~400 partes/mes** en el distrito piloto (**~700/mes** entre dos distritos), insumiendo **10 días hábiles × 10 hs efectivas (100 hs/mes · 4 partes/hora · 15 min/parte)**, con errores de carga y copias ciegas ante faltantes.

### 1.2 Por qué es un caso viable

| # | Requisito | Cómo se cumple en este caso |
| --- | --- | --- |
| 1 | Proceso repetitivo manual. | Data Entry carga a mano **400 partes/mes** en el distrito piloto (**100 hs/mes**, 4 partes/h). |
| 2 | Entrevista real al ejecutor. | Entrevista (`06/12/2026`) y retrospectiva (`14/12/2026`) con el **PO / Gerente de Mantenimiento** + consulta RRHH. |
| 3 | Documentos consultables. | Convenio y carga: `08–20`/`20–08`, `Fdo/FT`, `Franco Gozado`, `Desar/Perm`, `Traslado 10%/20%` y viandas (`1`/`2`/`2,5`). |
| 4 | Acción aprobada por persona. | Emisión de **Excel `.xlsx` 3 hojas + CSV 23 col.** bloqueada hasta aprobación de **Supervisor** o **Jefe de Área**. |
| 5 | Dos roles diferenciados. | **Supervisor / Jefe de Área** (solo su equipo) vs. **Data Entry RRHH** (emite `.xlsx`/CSV sin sueldos globales). |
| 6 | Medible hoy. | **400 partes/mes** (`100 hs/mes`, `15 min/parte`), **1%–2%** error en papel vs. carga manual. |
| 7 | Datos ficticios/anonimizados. | `SFI-PD-001` sin nombres, legajos ni logos reales (*San Francisco Internacional*, `EQ-101`). |
| 8 | Viable en 10 semanas. | Piloto acotado al distrito con Excel 3 hojas + CSV, sin depender de TI. |

## 2. Relevamiento

> **Entrevista y Retrospectiva PO · Gerente de Mantenimiento (con consulta a RRHH / Data Entry) · 06/12 y 14/12/2026** — Supervisa mantenimiento y el flujo de partes `SFI-PD-001` hacia aprobación de Jefatura y carga en Meta4.

### 2.1 Hallazgos del relevamiento

1. **Ritmo real medido (400 partes/mes · 100 hs/mes):** el distrito piloto procesa **~400 partes/mes** (**~700/mes** entre dos distritos) en **10 días hábiles × 10 hs** (**4 partes/h = 15 min/parte**); el error de papel es **1%–2%** frente al error predominante en Data Entry.
2. **Restricción de TI y 3 Excel:** `Export` se descarga *desde* Meta4 (sin carga directa aún sin TI). El PO pidió: (1) grilla digital tipo carga, (2) planilla de 23 col. `CAR_MNG_PARTES_DIARIOS`, y (3) resumen de `VARIABLES`.
3. **Vocabulario de carga y nómina:** pantalla (`Fdo/FT`, `Franco Gozado`, `Desar/Perm`, `Equipo`, `Viaje`), planilla 23 col. (`Adicional por Zona`, `Traslado`) y resumen (`Traslado Temporario 10%/20%`, `Horas Extras 50%/100%`, `Nocturnas 50%/100%`, `Feriado Nacional Pago`, `Hs Franco trabajado`).
4. **Faltantes y simulaciones:** ante partes tardíos copian el registro previo; el sistema debe alertar sin copiar a ciegas, enrutar supervisores al Jefe de Área y parametrizar bonos.

### 2.2 Mapa del proceso actual (7 pasos)

| Paso | Actividad | Responsable | Herramienta / Salida | Cuello |
| --- | --- | --- | --- | --- |
| 1 | Marcar `X` (`FRANCO`) y novedades (`"permanencia"`). | Operario / Sup. | `SFI-PD-001` → Parte manuscrito | No |
| 2 | Revisar y aprobar novedades (Jefe revisa al Sup.). | Sup. / Jefe Área | Revisión campo → Parte aprobado | No |
| 3 | Digitalizar y enviar lote a RRHH. | Sup. / Jefe Área | Foto / Mail → Lote (~400/mes) | No |
| 4 | Revisar faltantes o copiar período previo. | Data Entry RRHH | Historial → Novedad resuelta | **Sí** |
| 5 | Clasificar `08–20`/`20–08`, `Fdo/FT`, `Desar/Perm`. | Data Entry RRHH | Convenio → Horas y categorías | **Sí** |
| 6 | Calcular viandas (`1`/`2`/`2,5`) y adicionales. | Data Entry RRHH | Diagrama → Variables nómina | **Sí** |
| 7 | Tipear en Meta4 (`4 partes/h`) y atender reclamos. | Data Entry RRHH | Sistema → Novedades cargadas | **Sí** |

### 2.3 Cuello de botella y dato que lo respalda

> **Pasos 4 a 7 (Data Entry):** procesar **~400 partes/mes** consume **10 días hábiles × 10 hs = 100 hs/mes** (**4 partes/h · 15 min/parte**), mientras el papel solo tiene **1%–2%** de error (*fuente: relevamiento y retrospectiva PO/RRHH, 06/12 y 14/12/2026*).

## 3. Historias de usuario

### HU-01 · Digitalización y aprobación de novedades (Supervisor / Jefe de Área)

> **Como** Supervisor (de operarios) o Jefe de Área (de supervisores), **quiero** revisar los partes `SFI-PD-001` digitalizados con las categorías de carga (`Fdo/FT`, `Franco`, `Desar/Perm`, `Equipo`, `Viaje`) y alertas de faltantes, **para** aprobar novedades sin copiar períodos previos ni ver otros sectores.

1. ¿Ante faltantes o cruces tachadas marca `requiere_humano = True` con alerta sin autocompletar? *(Sí / No)*
2. ¿Usa el vocabulario de carga y enruta partes de supervisores al Jefe de Área? *(Sí / No)*
3. ¿Restringe la visibilidad de cada Supervisor o Jefe de Área únicamente a su sector? *(Sí / No)*

### HU-02 · Generación de Excel 3 hojas y CSV parametrizable (Data Entry RRHH)

> **Como** Data Entry de RRHH, **quiero** emitir un Excel `.xlsx` de 3 hojas (`Parte_Digitalizado`, `Export` 23 col. `CAR_MNG_PARTES_DIARIOS` y `Resumen_Variables`) + CSV desde partes aprobados con reglas configurables, **para** eliminar la consolidación manual antes de escalar a TI.

1. ¿Genera las 3 hojas (`Parte_Digitalizado`, `Export` 3 bloques/23 col. con `Adicional por Zona` y `Traslado`, `Resumen_Variables`) + CSV? *(Sí / No)*
2. ¿Bloquea el `.xlsx`/CSV sin aprobación humana o ante fallo de validación Pydantic (`Salida`)? *(Sí / No)*
3. ¿Calcula determinísticamente horas, feriados `100%`, viandas y adicionales mediante variables configurables? *(Sí / No)*

## 4. Medición

| Tipo | KPI | Unidad | Baseline | Meta | Medición |
| --- | --- | --- | --- | --- | --- |
| **Negocio 1** | Tiempo de carga | `min/parte` (`hs/mes`) | `15 min` (`4/h` · `100 hs/mes`, `400/mes`) | `<= 4 min` (`<= 27 hs/mes`, `-73%`) | Cronometraje tanda piloto (`~700/mes` en 2 distritos). |
| **Negocio 2** | Tasa de error | `% partes` | `> 2%` (`> 8/mes`, vs. `1%–2%` papel) | `< 1%` (`< 4/mes`) | Auditoría `.xlsx`/CSV vs. control manual RRHH. |
| **Técnico** | Calidad y costo | `%`, `ms`, `USD` | `0%` auto (`Gemma 4` local `$0.0`) | `>= 95%` visual, `100%` reglas, `<= 1` reintento | Evaluación `src/motor.py` (`50` partes). |

## 5. Alcance, riesgos y decisiones de diseño

### 5.1 Alcance

| Incluido | Fuera de alcance |
| --- | --- |
| Convenio y jerárquico (`SFI-PD-001`, ciclo `16–15`, `400/mes`). LLM local `$0`, motor determinístico y **Excel 3 hojas + CSV 23 col.** | Jefes/Gerentes (sistema aparte), app móvil y liquidación salarial. Integración directa a Meta4 (requiere TI). |
| Aprobación por sector (`Supervisor` / `Jefe Área`) y datos sintéticos. | Uso de PII, nombres, legajos o logos reales. |

### 5.2 Riesgos y mitigaciones

| ID | Riesgo | Mitigación |
| --- | --- | --- |
| **R-01** | Partes tardíos, cruces tachadas o ilegibles. | `confianza < 0.8` → `requiere_humano = True`, detalle de campos y 1 reintento. |
| **R-02** | Dependencia de TI para importar en Meta4. | Entregar valor inmediato con **3 hojas Excel + CSV** validado para presentar a TI. |
| **R-03** | Cambios en `Desarraigo`, `Traslado 10%/20%` o viandas. | Parámetros editables en `ConfigReglasLiquidacion` y cálculo en Python determinístico. |

### 5.3 Matriz de valor contra viabilidad (3 alternativas)

| Alternativa | Descripción | Valor / Viabilidad (10 sem.) | Cuadrante | ¿Elegida? |
| --- | --- | --- | --- | --- |
| **Alt. 1 · App móvil** | Reemplazar papel por carga en celular. | Alto valor / Baja viabilidad: resistencia operativa y menor fuerza legal que firma física. | Estratégico | No |
| **Alt. 2 · LLM + Excel 3 hojas/CSV** | Digitalizar `SFI-PD-001`, validar HITL y emitir `.xlsx` + CSV. | Alto valor / Alta viabilidad: ataca `100 hs/mes` sin esperar a TI y alinea formato Meta4. | Quick Win | **Sí** |
| **Alt. 3 · OCR rígido** | Plantilla fija y macros de Excel. | Bajo valor / Baja viabilidad: falla con tachaduras, texto libre y reglas variables. | Descartar | No |

### 5.4 Por qué elegimos esta alternativa y decisiones de diseño

Se elige la **Alt. 2 (Quick Win)** porque reduce el cuello real (**100 hs/mes en 400 partes/mes**) entregando los **3 Excel exactos del negocio** sin depender de TI y conservando la firma física. Combina **LLM local (`ai/gemma4`, `$0`) o cloud intercambiable** (`src/motor.py`), **cálculo determinístico** en Python y **bloqueo HITL** previo a exportar.
