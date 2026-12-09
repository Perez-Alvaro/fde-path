# Pre-Entrega 1: Ficha de diseño del caso

**Empresa de Servicios Petroleros — RRHH / Mantenimiento** · Partes Diarios (`Meta4`) · **Perez, Álvaro** · `06/12/2026`

---

## 1. El caso

### 1.1 Descripción del caso

- **Proceso:** Digitalización de partes quincenales manuscritos (`SFI-PD-001`) y cálculo/exportación de horas normales, extras, nocturnas, feriados, francos, permanencia y viandas para el cierre (`16 al 15`) en Meta4.
- **Empresa:** Empresa de Servicios Petroleros — RRHH / Liquidación sobre personal de convenio y petrolero jerárquico (Mantenimiento y operación; Jefes y Gerentes usan un sistema aparte).
- **Quién lo hace hoy:** Cadena **Operario → Supervisor / Jefe de Área → Data Entry (RRHH)** en Meta4 (sistema que admite importación CSV).
- **Problema actual:** El error en papel es bajo (**1%–2%**), pero Data Entry tipea a mano **500 legajos cada 15 días**, concentrando errores de carga, atrasos por faltantes (copian el registro previo) y reclamos post-cierre.

### 1.2 Por qué es un caso viable

| # | Requisito | Cómo se cumple en este caso |
| --- | --- | --- |
| 1 | Proceso repetitivo hecho a mano hoy. | Data Entry tipea a mano **500 legajos cada 15 días** en Meta4 (23 columnas diarias). |
| 2 | Entrevista a persona real que lo ejecuta. | Entrevista realizada el `06/12/2026` al **Gerente de Mantenimiento** + consulta a RRHH / Data Entry. |
| 3 | Documentos consultables por el asistente. | Reglas de convenio: franjas `08–20` / `20–08`, feriados `100%`, diagramas `14×7`/`10×5`/`8×4`, `"permanencia"` `7×7` y viandas (`1` / `2` / `2,5`). |
| 4 | Acción sobre sistema aprobada por persona. | Exportación del **CSV de 23 columnas para Meta4**, bloqueada hasta aprobación del **Supervisor** o **Jefe de Área**. |
| 5 | Dos roles con distinta visibilidad. | **Supervisor / Jefe de Área** (solo aprueba su equipo) vs. **Data Entry RRHH** (consolida e importa CSV sin exponer liquidación global). |
| 6 | Medible hoy (tiempo, costo o errores). | Volumen fijo de **500 legajos/15 días**, **1%–2%** error en papel de origen y error predominante en la carga de Data Entry. |
| 7 | Datos ficticios o anonimizados. | Partes `SFI-PD-001` sin nombres, legajos reales ni firmas visibles; validación con legajos sintéticos. |
| 8 | Implementable en 10 semanas. | Piloto acotado a convenio/jerárquico usando la importación **CSV nativa de Meta4**, sin cambiar el papel en campo. |

## 2. Relevamiento

### 2.1 Entrevista

> **Gerente de Mantenimiento (con consulta operativa a RRHH / Data Entry) · 06/12/2026** — Supervisa mantenimiento y el flujo de partes quincenales `SFI-PD-001` (operarios y supervisores full time) hacia la aprobación de Jefatura de Área y la carga en Meta4.

### 2.2 Hallazgos de la entrevista

1. **Error predominante en Data Entry (500 legajos/15 días):** aunque Meta4 soporta **CSV**, Data Entry carga todo a mano; el error de origen en papel es solo **1%–2%**, mientras el grueso de los errores ocurre al tipear en Meta4.
2. **Retroceso y copia ciega ante faltantes:** si llegan partes tarde o incompletos, Data Entry frena el cierre y copia el registro previo; las horas extra omitidas no se rectifican sin reclamo formal ante RRHH.
3. **Reglas mixtas de grilla `X`, diagramas y texto libre:** diurno `08–20 hs` común vs. nocturno `20–08 hs` bonificado; feriados `100%`; viandas (`8 hs → 1`, `>10/12 hs → 2`, `Des/Mer → 0,5`); y `7×7` o `"permanencia"` en *Observaciones* con bono exclusivo (acumulable con nocturnas) y `2,5` viandas.
4. **Cadena de aprobación y simulaciones:** los supervisores full time también cargan parte revisado por el **Jefe de Área** (Jefes y Gerentes usan otro sistema). RRHH pide parametrizar bonificaciones para simular escenarios.

### 2.3 Mapa del proceso actual (7 pasos)

| Paso | Actividad | Responsable | Herramienta / Salida | Cuello |
| --- | --- | --- | --- | --- |
| 1 | Marcar cruces `X` (o `FRANCO`) y novedades (`"permanencia"`). | Operario / Supervisor | Formulario `SFI-PD-001` → Parte manuscrito | No |
| 2 | Revisar y aprobar novedades (Jefe de Área revisa al Sup.). | Supervisor / Jefe de Área | Revisión en campo → Parte aprobado | No |
| 3 | Digitalizar y enviar el lote quincenal a RRHH. | Supervisor / Jefe de Área | Foto / Escáner / Mail → Lote de 500 legajos | No |
| 4 | Verificar faltantes; si faltan datos, retroceder o copiar previo. | Data Entry (RRHH) | Lote + historial Meta4 → Novedad resuelta | **Sí** |
| 5 | Contar `X` (`08–20` vs. `20–08`), restar 8 hs y validar feriados. | Data Entry (RRHH) | Imagen + convenio → Horas normales/extras | **Sí** |
| 6 | Calcular viandas (`1`/`2`/`2,5`) y bono `7×7` `"permanencia"`. | Data Entry (RRHH) | Observaciones + diagrama → Viandas y bonos | **Sí** |
| 7 | Tipear 23 columnas a mano en Meta4 y atender reclamos. | Data Entry (RRHH) | Pantalla Meta4 → Liquidación cargada | **Sí** |

### 2.4 Cuello de botella y dato que lo respalda

> **Pasos 4 a 7 (Data Entry en Meta4):** hoy se cargan a mano **500 legajos cada 15 días** celda por celda en lugar de importar CSV, con apenas **1%–2%** de error en papel de origen frente a una tasa de error predominante generada al tipear en Data Entry (*fuente: entrevista al Gerente de Mantenimiento y consulta a RRHH / Data Entry, 06/12/2026*).

## 3. Historias de usuario

### HU-01 · Revisión y aprobación de novedades (Supervisor / Jefe de Área)

> **Como** Supervisor (para operarios) o Jefe de Área (para supervisores), **quiero** revisar los partes `SFI-PD-001` pre-procesados con alertas de faltantes y detección de `"permanencia"`, **para** aprobar o corregir novedades de mi equipo sin copiar registros previos a ciegas ni ver otros sectores.

1. ¿Ante datos faltantes o cruces dudosas muestra el historial previo solo como alerta bloqueante sin autocompletar de forma definitiva? *(Sí / No)*
2. ¿Detecta la marca `"permanencia"` en *Observaciones* o el diagrama `7×7` y enruta los partes de supervisores al Jefe de Área? *(Sí / No)*
3. ¿Restringe la visibilidad de cada Supervisor o Jefe de Área exclusivamente a los legajos asignados a su sector? *(Sí / No)*

### HU-02 · Consolidación y exportación CSV parametrizable (Data Entry RRHH)

> **Como** Data Entry de RRHH, **quiero** generar un archivo CSV de 23 columnas compatible con Meta4 desde los partes aprobados aplicando reglas y bonificaciones configurables, **para** eliminar la carga manual celda por celda y simular escenarios antes del cierre.

1. ¿Aplica las franjas `08–20` / `20–08`, feriados al `100%`, viandas (`1` / `2` / `2,5`) y permanencia `7×7` usando valores configurables? *(Sí / No)*
2. ¿Bloquea la exportación al CSV de cualquier parte sin aprobación humana del Supervisor/Jefe o que falle la validación de campos obligatorios? *(Sí / No)*
3. ¿Genera un archivo CSV con las 23 columnas exactas requeridas por la Pantalla de Carga de Meta4 listo para importar? *(Sí / No)*

## 4. Medición

| Tipo | KPI | Unidad | Valor actual | Meta | Método de medición |
| --- | --- | --- | --- | --- | --- |
| **Negocio 1** | Cobertura por CSV pre-validado en Meta4 | `% legajos por CSV` | `0%` (`500 legajos/15 días` cargados a mano) | `>=80%` (`>=400 legajos/15 días`) | Auditoría quincenal comparando legajos importados por CSV frente a carga manual en Meta4. |
| **Negocio 2** | Tasa de error de carga en Meta4 | `% legajos con error` | `>2%` (`>10 legajos/15 días`, superior al `1%–2%` en papel; a calibrar en auditoría inicial) | `<1%` (`<5 legajos/15 días`) | Auditoría quincenal de reclamos y reliquidaciones post-cierre sobre los 500 legajos. |
| **Técnico** | Exactitud de extracción (`X` / `"permanencia"`) y cálculo (23 col.) | `% celdas exactas` | `0%` automatizado (referencia manual medida sobre 50 partes anonimizados) | `>=95%` exactitud visual y `100%` en reglas de cálculo | Evaluación automática contra un conjunto de 50 partes anonimizados validado por RRHH. |

## 5. Alcance, riesgos y decisiones de diseño

### 5.1 Alcance

| Incluido | Fuera de alcance |
| --- | --- |
| Personal de convenio y petrolero jerárquico (`SFI-PD-001`, ciclo `16 al 15` hacia Meta4). | Jefes y Gerentes (sistema aparte) y app móvil en campo. |
| Consulta de reglas, cálculo parametrizable (`08–20`/`20–08`, feriados `100%`, `7×7`, viandas `1`/`2`/`2,5`). | Liquidación monetaria de haberes, recibos o escritura directa sin CSV. |
| Aprobación por Supervisor / Jefe de Área por sector y CSV de 23 col. con datos ficticios. | Importación automática sin aprobación humana o uso de PII real. |

### 5.2 Riesgos y mitigaciones (3 riesgos)

| ID | Riesgo | Mitigación |
| --- | --- | --- |
| **R-01** | Partes tardíos o incompletos que induzcan a copiar a ciegas el período previo. | Mostrar el historial previo solo como sugerencia con alerta bloqueante hasta confirmación explícita. |
| **R-02** | Omisión o mala lectura de `"permanencia"` manuscrita o cruces `X` tachadas. | Cruzar lectura visual de la imagen con el diagrama `7×7`, resaltar el texto y exigir revisión humana. |
| **R-03** | Cambios en valores de bonos nocturnos, permanencia o viandas entre simulaciones. | Externalizar todas las bonificaciones y topes en parámetros editables sin modificar reglas fijas. |

### 5.3 Matriz de valor contra viabilidad (3 alternativas)

| Alternativa | Descripción | Valor / Viabilidad (10 sem.) | Cuadrante | ¿Elegida? |
| --- | --- | --- | --- | --- |
| **Alt. 1 · App móvil en campo** | Reemplazar el parte en papel por carga desde celular. | Alto valor / Baja viabilidad: la firma en papel tiene mayor fuerza legal que un check en app si se declaran horas de más. | Proyecto Estratégico | No |
| **Alt. 2 · Asistente + reglas configurables + CSV** | Leer `SFI-PD-001`, aplicar reglas configurables, aprobar y exportar CSV. | Alto valor / Alta viabilidad: ataca error en 500 legajos/15 días, usa CSV nativo de Meta4 y conserva la firma física. | Quick Win | **Sí** |
| **Alt. 3 · OCR rígido sin IA** | Plantilla fija por coordenadas y macros de Excel. | Bajo valor / Baja viabilidad: falla ante tachaduras, `"permanencia"` en texto libre y reglas variables. | Tarea de Relleno (Descartar) | No |

### 5.4 Por qué elegimos esta alternativa y decisiones de diseño

Se elige la **Alternativa 2 (Quick Win)** porque aprovecha que **Meta4 ya admite importación CSV**, ataca el cuello de botella real (carga manual de Data Entry sobre **500 legajos/15 días**) y conserva la firma manuscrita en papel —que ofrece mayor respaldo legal que un check en una app móvil ante disputas por horas declaradas de más.

- **Reglas consultables:** repositorio con normativa de convenio, diagramas y viandas.
- **Cálculo parametrizable:** variables editables para simular bonificaciones sin tocar la lógica fija.
- **Aprobación diferenciada:** validación humana obligatoria de Supervisor o Jefe de Área antes del CSV.
- **Exclusión explícita:** Jefes y Gerentes quedan fuera por operar en un sistema distinto.
