# HANDOFF — Contexto del Proyecto `fde-path` (Forward Deployed Engineer)

**Fecha de corte:** `19/12/2026`  
**Autor:** Álvaro Perez (Estudiante avanzado de Ingeniería en Sistemas de Información — UTN FRC)  
**Repositorio:** `https://github.com/Perez-Alvaro/fde-path.git`  
**Estado Git actual:** rama `main` · `HEAD = 9a3caf5` · etiqueta `pe2` pusheada a `origin`

---

## 1. Propósito y Rol del Asistente

Este documento permite retomar el proyecto desde otra notebook (y en una nueva conversación de IA) sin perder contexto técnico, reglas de negocio ni restricciones de privacidad.

- **Rol esperado del asistente:** consultor técnico senior con mentalidad **Forward Deployed Engineer (FDE)** — foco en impacto operativo medible, integración realista, separación estricta entre LLM y cálculo determinístico, *Human-in-the-Loop* (HITL), permisos por rol (RBAC) y observabilidad.

---

## 2. Regla Crítica de Anonimidad (OBLIGATORIA)

El Product Owner (PO) exigió **anonimidad total** por motivos laborales. Bajo ninguna circunstancia se deben usar nombres reales de la empresa, logotipos, códigos internos de formulario ni datos personales reales (PII) en código, commits, PDFs, Drive ni fixtures.

**Identidad ficticia oficial obligatoria en todo el repo:**
- **Empresa:** `San Francisco Internacional` (`SAN FRANCISCO`) / en la ficha formal: *Empresa de Servicios Petroleros*
- **Formulario:** `SFI-PD-001`
- **Equipos ficticios:** `EQ-101`, `EQ-102`, `EQ-201` (y `SFI-101`, `BASE-NORTE`, `ZONA-A` en el generador legado de chunks)
- **Centros de coste ficticios:** `CC-1001`, `CC-2002`
- **Bases / Distritos:** `Taller Base Norte`, `Base Operativa Sur`, *distrito piloto* / *dos distritos operativos*
- **Archivos excluidos de Git (`.gitignore`):** `.env` e `inputs/` (nunca versionar ni subir a la nube).

---

## 3. Contexto de Negocio, Baseline Real y KPIs (Consolidado con PO)

### El problema operativo
- **Proceso:** Digitalizar partes diarios/quincenales manuscritos (`SFI-PD-001`, ciclo `16 al 15`) del personal de convenio y petrolero jerárquico (Mantenimiento y operación). *Excluye Jefes y Gerentes (sistema aparte).*
- **Cadena actual:** `Operario → Supervisor / Jefe de Área → Data Entry (RRHH)` cargando **manualmente** en Meta4.
- **Restricción de TI:** El archivo `Export` que se conoce se descarga *desde* Meta4 hacia Excel; hoy **no existe importación masiva directa habilitada sin involucrar a TI**. Por eso el MVP no promete integración directa al ERP.
- **Baseline real medido (retrospectiva PO `14/12/2026`):**
  - Volumen distrito piloto: **~400 partes/mes** (**~700/mes** entre dos distritos como potencial de escalamiento).
  - Esfuerzo manual actual: **10 días hábiles × 10 hs efectivas = 100 hs-hombre/mes** (**4 partes/hora = 15 min/parte**).
  - Error en origen (papel): **1%–2%** (el grueso de los errores ocurre al tipear manualmente en Data Entry).

### Pipeline acordado en 3 etapas Excel + CSV (bloqueado sin HITL)
1. **Hoja 1 — `Parte_Digitalizado`** *(salida estructurada del LLM, vocabulario exacto de pantalla de carga):*
   - Columnas: `Fecha`, `H. Inicio`, `H. Hasta`, `hs Trab`, `E 50`, `Fdo/FT` (`Feriado` | `Fco Trabajado`), `Franco` (`0` | `Franco Gozado`), `Desar/Perm` (`Desarraigo` | `Permanencia`), `Equipo`, `Viaje`, `Comentario`.
2. **Hoja 2 — `Export`** *(cálculo determinístico en Python, 3 bloques exactos + `.csv` paralelo):*
   - `CAR_ROL_TAREAS_JOB`: `Código puesto`, `Id centro coste`.
   - `CAR_MNG_PARTES_DIARIOS` (**23 columnas exactas**): `Fecha de Parte Diario`, `Horas Trabajadas`, `Horas extras al 50`, `Horas extras al 100`, `Horas Nocturnas`, `Horas Nocturna al 50`, `Horas Nocturna al 100`, `Horas Franco`, `Feriado Nacional`, `Dias de Franco`, `Franco Gozado`, `Id Rol de Tarea`, `Vianda Desayuno`, `Vianda Alm/Cena`, `Vianda Acta`, `Adicional por Zona`, `Traslado`, `Guardia Pasiva`, `Id Equipo`, `Id Yacimiento`, `Tiempo de Viaje`, `Id Cliente`, `Comentario`.
   - `CAR_MNG_CABECERA_PARTE_DIARIO` (**8 columnas exactas**): `Fecha Inicio Periodo`, `Fecha Fin Periodo`, `Id Legajo`, `Apellido y Nombre`, `Id Periodo`, `Fecha de Inicio`, `Puesto`, `Centro de coste`.
3. **Hoja 3 — `Resumen_Variables`** *(agregación determinística estilo `VARIABLES` de recibo):*
   - `Tiempo de Viaje`, `Traslado Temporario 20%`, `Traslado Temporario 10%`, `Horas Extras al 50%`, `Horas extras nocturnas al 50%`, `Horas Extras Nocturnas al 100%`, `Horas Extras al 100%`, `Feriado Nacional Pago`, `Hs Franco trabajado`, más `Vianda Desayuno`, `Vianda Alm/Cena`, `Vianda Acta`, `Adicional por Zona`, `Desarraigo` y `Permanencia`.

### Reglas determinísticas clave (en Python, nunca en el LLM)
- **Franjas horarias:** `08:00–20:00` diurna (pago común) vs. `20:00–08:00` nocturna (bonificada).
- **Jornada base y extras:** se restan `8.0 hs` implícitas del básico; el excedente pasa a extras `50%` (`E 50` / `N. 50`).
- **Feriados (`Feriado`):** pago doble (`100%` en `E 100` / `N. 100`) y `Feriado Nacional = 1.0`.
- **Viandas:** `>= 8 hs` → `1` (`Alm/Cena`), `> 10 hs` → `2` (`Alm/Cena` + `Acta`), `Permanencia (7×7)` → `2.5` (`Alm/Cena` + `Acta` + `0.5 Vianda Desayuno`).
- **HITL y RBAC:** `Operario` → aprueba `Supervisor`; `Supervisor` → aprueba `Jefe de Área`. `Data Entry RRHH` emite `.xlsx`/CSV solo desde partes aprobados (`aprobado_hitl=True`, si no lanza `PermissionError`).
- **Pendiente de calibrar con RRHH:** factores porcentuales exactos de `Desarraigo` y `Traslado Temporario 10%/20%` (ya externalizados en `ConfigReglasLiquidacion`).

### KPIs oficiales (PE1 rectificada)

| Tipo | KPI | Unidad | Baseline | Meta | Medición |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Negocio 1** | Tiempo de carga | `min/parte` (`hs/mes`) | `15 min` (`4/h` · `100 hs/mes`, `400/mes`) | `<= 4 min` (`<= 27 hs/mes`, `-73%`) | Cronometraje tanda piloto (`~700/mes` en 2 distritos). |
| **Negocio 2** | Tasa de error | `% partes` | `> 2%` (`> 8/mes`, vs. `1%–2%` papel) | `< 1%` (`< 4/mes`) | Auditoría `.xlsx`/CSV vs. control manual RRHH. |
| **Técnico** | Calidad y costo | `%`, `ms`, `USD` | `0%` auto (local `$0.0` / ref. cloud) | `>= 95%` visual, `100%` reglas, `<= 1` reintento | Evaluación `src/evaluar_pe2.py` (`usage`, `USD`, `ms`). |

---

## 4. Estado Actual de Entregas, Código y Drive

### Historial de commits y etiquetas (`main`)
- `9a3caf5` (`HEAD`, `tag: pe2`, `origin/main`): `feat(pe2): separar prompts system/user, guard de precios y KPIs por separado`
- `e1a880b`: `feat(pe2): motor LLM base con Anthropic, validacion Pydantic y evaluacion`
- `8249d52`: `pre entrega 1 lista` *(historial ya reescrito y limpio de datos reales)*
- `18cdf91`: `chore: initial dev environment setup...`
- `2890e5d`: `Initial commit`

### Entregas completadas
- **PE1 (Ficha de diseño del caso):** rectificada a 4 páginas exactas, sincronizada en Google Drive (`t.0`, manteniendo `t.dp9prmoqt1rk` intacta) y anonimizada con `SFI-PD-001`. *(El PDF local de PE1 fue eliminado del repo por limpieza; se re-exporta desde Drive si hace falta).*
- **PE2 (Motor LLM Base y Validación Estructurada):** completada y etiquetada como `pe2` en GitHub.
  - Proveedor por defecto en `src/motor.py`: `anthropic` (`claude-haiku-4-5-20251001`), intercambiable por env (`LLM_PROVIDER`) a `openai`, `gemini`, `groq` o `local` (**Docker Model Runner `ai/gemma4:e4b-qat`**, costo `$0`).
  - Prompts separados en `src/prompts/system_extraccion_parte.txt` y `src/prompts/user_extraccion_parte.txt`.
  - Validación Pydantic v2 (`Entrada`, `FilaCargaParte`, `Salida`), 1 reintento guiado por campo fallido (`_extraer_campos_fallidos`), captura de errores de API (`ErrorEstructuradoMotor`), guard de precios y `src/evaluar_pe2.py` con KPIs por separado.
  - Evidencia PE2: **5/5 consultas válidas** con Anthropic (`~$0.0044`/parte, `~$1.74`/mes proyectado para 400 partes/mes), incluyendo reintento real en la consulta #4 (confusa). *(Nota menor: si el PDF local `FDE_PE2_Perez_Alvaro.pdf` se re-exporta, verificar el conteo actual de tests con `pytest`).*

### Estructura activa del repositorio
```text
fde-path/
├── .env.example                        # Solo nombres de variables (sin valores)
├── .gitignore                          # Excluye .env, .venv, inputs/ y datos locales
├── pyproject.toml                      # Configuración pytest
├── requirements.txt                    # pydantic, httpx, fastapi, openai, anthropic, openpyxl, redis, etc.
├── README.md                           # Guía reproducible desde clon limpio
├── HANDOFF.md                          # Este documento
├── infra/docker-compose.yml            # PostgreSQL + Redis (sin residuos de Odoo)
├── src/
│   ├── motor.py                        # Motor LLM PE2 + ProveedorLLM + --demo-error
│   ├── evaluar_pe2.py                  # Evaluación de 5 consultas PE2 + métricas
│   ├── contracts/parte_personal.py     # Entrada, FilaCargaParte, Salida, Export (23 cols), ResumenVariables, RagChunkContrato
│   ├── prompts/
│   │   ├── system_extraccion_parte.txt # Prompt de sistema separado
│   │   └── user_extraccion_parte.txt   # Plantilla de usuario separada
│   ├── exporters/excel_exporter.py     # Exportador determinístico Excel 3 hojas (.xlsx) + CSV con bloqueo HITL
│   ├── synthetic/generar_partes.py     # Generador sintético reproducible (JSON, JSONL, XLSX, CSV)
│   └── cache/redis_cache.py            # Caché Redis (preparada para Módulo 8)
├── data/synthetic/                     # Fixtures 100% ficticios (JSON, JSONL, XLSX, CSV)
├── tests/                              # test_llm_cache.py, test_motor_pe2.py, test_parte_personal_contrato.py
└── teorico/                            # Docs PE1 (plantilla, workflows, guion PO) + program-summary.pdf
```
*(Se eliminaron `practice/`, `src/services/` legacy simulado y las referencias viejas de Odoo en `docker-compose.yml` / `.gitignore`).*

### Google Drive (`CODER FDE` — ID `1MLZaEfI1tMXmBiFnzNXRP3Q_Bx-waII0`)
Todos los archivos fueron auditados con **0 coincidencias** de datos reales:

| Archivo en Drive | URL |
| :--- | :--- |
| `FDE_PE1_Perez_Alvaro` *(tabs: `t.0` Ficha entregable, `t.dp9prmoqt1rk` Control y Rúbrica)* | https://docs.google.com/document/d/1egc50erkF-XlFwIGAnss9kYOBMpyS_ZjbQTf32wNgQw/edit |
| `PE1 - Workflows del Agente y Reglas de Negocio (San Francisco Internacional)` | https://docs.google.com/document/d/1oyHuKc8mGaKrSm3sFjcRqeydvQHDJ_ESlHlprYy4mGU/edit |
| `PE1 - Guion de Entrevista PO (Caso San Francisco Internacional)` | https://docs.google.com/document/d/1VKFPhMoy5QOUv7IPHP9Unf8E384DqC5JFGt_I_q7Sck/edit |
| `Framework FDE - Relevamiento y Diseño de Propuestas de IA` | ID `1QbIIJ1cM4INgj49jSDeBsjnDQe1OsHsHX_LalUUG6KY` |

---

## 5. Cómo Retomar en la Otra Notebook (Windows PowerShell)

```powershell
# 1. Clonar el repo (o hacer git pull si ya está clonado)
git clone https://github.com/Perez-Alvaro/fde-path.git
cd fde-path

# 2. Crear venv e instalar dependencias (Python 3.11/3.12)
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# 3. Configurar entorno local
Copy-Item .env.example .env
# Completar LLM_PROVIDER=anthropic + ANTHROPIC_API_KEY=...
# (O LLM_PROVIDER=local + Docker Model Runner: docker model pull ai/gemma4:e4b-qat)

# 4. Verificar entorno
.\.venv\Scripts\pytest.exe -v
.\.venv\Scripts\python.exe src/motor.py --demo-error
```

### Archivos locales NO versionados (copiar aparte solo si los necesitás)
- `.env` (claves de API locales — **nunca commitear**).
- `inputs/` (PDFs originales privados — **nunca commitear**).
- `FDE_PE2_Perez_Alvaro.pdf` (actualmente *untracked* en la raíz de esta notebook).
- `propuestas/` (actualmente *untracked*; documentos comerciales separados de Jemer/Odoo que no forman parte de este entregable).

*(Nota adicional de seguridad: si el repo de GitHub aún está Público, conviene mantenerlo o pasarlo a **Private** en Settings).*

---

## 6. Próximos Pasos (PE3 en adelante)

- **PE3 — RAG / Base de conocimiento:** indexar normativa/glosario anonimizado (`F.T.`, `F.C.`, `F.N.T.`, `T.T.`, franjas, viandas `1/2/2.5`, `Permanencia 7×7`) y chunks `RagChunkContrato` (`data/synthetic/rag_chunks.jsonl`) en `ChromaDB` con embeddings locales (`EmbeddingGemma`) o cloud, conectándolo a `src/motor.py` con citas trazables.
- **PE4 — Agente y acción HITL:** orquestar el flujo con `LangGraph` (ingesta → RAG → validación Pydantic → cola de aprobación Supervisor/Jefe → emisión `.xlsx` 3 hojas + CSV).
- **PE6 — Evaluación:** correr suite sistemática sobre dataset ampliado (50 partes sintéticos) contra los KPIs de PE1.
- **Módulo 8 — Despliegue y operación:** integrar `src/cache/redis_cache.py` (ya implementado y testeado), observabilidad y `docker-compose.yml`.

---

## 7. Prompt de Arranque para la Nueva Notebook

Pegá esto como primer mensaje al abrir el repo en la otra máquina:

> *"Actuá como mi consultor técnico FDE en este curso. Leé `HANDOFF.md`, `README.md` y `src/motor.py` para tomar el contexto completo (respetando estrictamente la anonimidad de San Francisco Internacional / `SFI-PD-001`). Verificá que el entorno y `pytest` estén en verde, y avisame para arrancar con la siguiente pre-entrega."*
