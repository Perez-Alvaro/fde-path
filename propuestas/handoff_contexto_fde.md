# Handoff — Contexto de Trabajo, Copilot FDE y Estado del Repo

**Fecha:** 2026-12-19  
**Repositorio:** `fde-path` (`https://github.com/Perez-Alvaro/fde-path.git`)  
**Propósito:** Retomar el rol de copiloto técnico y de organización desde otra notebook con todo el contexto personal, reglas de trabajo, estado real del repositorio y próximos hitos consolidados.

---

## 1. Perfil y Contexto Profesional

- **Quién:** Álvaro Pérez (23 años, nacido en Neuquén, reside en Córdoba Capital, Argentina).
- **Formación:** Estudiante de 5.º año de Ingeniería en Sistemas de Información en la UTN FRC (curso 5K1), Técnico Electrónico en Automatización, y certificado en Diseño UX/UI y Análisis de Negocios. *(Datos personales sensibles, como el número de legajo, se omiten del repositorio por higiene.)*
- **Experiencia previa:** Pasantía técnica en **Pason Systems** (medición de sensores y procesamiento de datos en tiempo real para Oil & Gas), diseño UX/UI y proyectos propios:
  - *Fitter* (ERP/POS y e-commerce automatizado)
  - *Mock Fitness SaaS*
  - *Sustento*
  - Sistema de gestión para fundación
  - *Prototipo E.C.O.*
- **Comunidad / Logística:** Coordinación de equipo y logística en la pastoral de los Capuchinos (eventos con ~160 jóvenes).
- **Enlaces clave:**
  - Portfolio: <https://alvaro-portfolio-delta.vercel.app/>
  - LinkedIn: <https://www.linkedin.com/in/alvaro-perez-912439268/>
  - GitHub: `Perez-Alvaro`
- **Búsqueda laboral:** Pasantías (idealmente 20 hs semanales, turno mañana o horario flexible) o roles Trainee/Junior en Córdoba o remotos orientados a **Análisis Funcional**, **Automatización**, **Integraciones/APIs**, **Datos/KPIs** y **Desarrollo con IA**. Postulaciones en curso/recientes en SEU UTN FRC (E Solutions, Banco Roela, Dayco) y portales de Córdoba/Renault.

---

## 2. Reglas de Trabajo y Modo Copiloto

*(Instrucciones directas para el agente en la otra notebook.)*

- **Stack principal:** Python 3.12, Pydantic v2, FastAPI, SQL (PostgreSQL / SQL Server / Supabase), Docker, React, Node.js, Git/GitHub, Figma, Jira/Confluence.
- **Regla de práctica manual de código base:** Cuando Álvaro practique fundamentos de **Python, Pydantic, SQL, `pytest` y debugging**, **no resolver todo el código de golpe**. Guiar paso a paso con consignas, pistas, revisión o diagnóstico para que escriba a mano y recupere fluidez. Usar al agente para estructura, revisión, diagnóstico guiado y arquitectura cuando corresponda.
- **Modelos y APIs:** No cuenta con Claude Pro. Usa APIs comerciales/gratuitas (**Anthropic**, **OpenAI**, **Gemini**, **Groq**) y modelos abiertos locales como **Google Gemma 4** en Docker Model Runner / vLLM.
  - Ver investigación técnica detallada de hardware, latencia, Docker y privacidad en [`propuestas/handoff_llm_local_gemma.md`](./handoff_llm_local_gemma.md).
- **Estilo de respuesta:** Claro, directo, accionable y en español rioplatense. Ayudar a organizar carpetas, scripts, tests, pre-entregas y documentación paso a paso según la etapa vigente.

---

## 3. Programa Forward Deployed Engineer (Coderhouse) + Puente Odoo 17/18

- **Curso FDE (Coderhouse):** Inicio el **2 de diciembre de 2026** (10 semanas, 10 módulos y 10 pre-entregas acumulativas sobre un mismo caso real y un único repositorio con etiquetas `git tag pe2`, `pe8` y `final`).
- **Puente práctico con Odoo 17/18 Community:** Flujo funcional *Lead-to-Cash*, External API, ORM con modelos/vistas/permisos y servidor MCP conectado a datos/procesos de Odoo como complemento práctico al proyecto integrador.

---

## 4. Estado Real del Repositorio al 19/12/2026

### Caso de uso implementado
- **Digitalización y Control de Partes de Personal (`SFI-PD-001`)** — Empresa de Servicios Petroleros (RRHH / Mantenimiento).
- **Flujo objetivo:** Partes diarios manuscritos hacia **pipeline de 3 etapas en Excel (`.xlsx` de 3 hojas)** (`Parte_Digitalizado` → planilla `CAR_MNG_PARTES_DIARIOS` de 23 columnas → `Resumen_Variables`) + **CSV validado**, con destino operativo Meta4 y control humano (*Human-in-the-Loop*).
- **Métricas de relevamiento (baseline):** ~400 partes/mes en distrito piloto (~700/mes entre dos distritos), **100 hs/mes** (10 días × 10 hs · 4 partes/h · 15 min/parte), **1%–2%** error en papel vs. error predominante en carga manual de Data Entry.
- **Meta KPI negocio:** Reducir tiempo de carga a `<= 4 min/parte` (`<= 27 hs/mes`, `-73%`) y tasa de error a `< 1%`.
- **Privacidad:** `inputs/` y `.env` están excluidos en `.gitignore`. Todos los legajos, nombres, códigos de formulario (`SFI-PD-001`), equipos (`EQ-101`..`EQ-201`) y datos de `data/synthetic/` son **100% sintéticos**.

### Commits, rama y tags en `origin/main`
- **Rama:** `main` (sincronizada con `origin/main`).
- **Tag existente:** `pe2` (apunta al commit `f49fd729999da375f3e60ca806add61a3ee965e`).
- **Últimos commits:**
  - `9a3caf5` — `feat(pe2): separar prompts system/user, guard de precios y KPIs por separado`
  - `e1a880b` — `feat(pe2): motor LLM base con Anthropic, validacion Pydantic y evaluacion`
  - `8249d52` — `pre entrega 1 lista`
  - `18cdf91` — `chore: initial dev environment setup for Python, FastAPI, pytest, and Docker`
  - `2890e5d` — `Initial commit`

### Estructura trackeada destacada
- **Documentación PE1 (`teorico/`):**
  - `teorico/pre-entrega-1-plantilla.md`
  - `teorico/pre-entrega-1-guion-entrevista-po.md`
  - `teorico/pre-entrega-1-workflows-agente.md`
  - `teorico/program-summary.pdf`
- **Motor y contratos PE2 (`src/`):**
  - `src/motor.py` — Motor LLM (abstracción `ProveedorLLM`, medición de tokens/costo/latencia, reintento y errores estructurados).
  - `src/evaluar_pe2.py` — Evaluación de las 5 consultas PE2 + tabla de métricas.
  - `src/contracts/parte_personal.py` y `src/contracts/llm.py` — Contratos Pydantic v2.
  - `src/prompts/system_extraccion_parte.txt` y `src/prompts/user_extraccion_parte.txt` — Plantillas separadas del código.
  - `src/exporters/excel_exporter.py` — Generador determinístico `.xlsx` 3 hojas + CSV.
  - `src/synthetic/generar_partes.py` — Generador determinístico de fixtures sintéticos.
  - `src/cache/redis_cache.py` — Caché Redis opcional.
- **Datos sintéticos (`data/synthetic/`):** `partes_ficticios.json`, `rag_chunks.jsonl`, `ejemplo_pipeline_3_hojas.xlsx`, `ejemplo_export_23cols.csv`.
- **Tests (`tests/`):** `test_parte_personal_contrato.py`, `test_motor_pe2.py`, `test_llm_cache.py`.
- **Infraestructura:** `infra/docker-compose.yml` (`postgres:16-alpine` y `redis:7-alpine`).

### Archivos locales sin trackear en la notebook de origen (19/12/2026)
- `FDE_PE2_Perez_Alvaro.pdf`
- `propuestas/handoff_llm_local_gemma.md`
- `propuestas/handoff_contexto_fde.md` *(este archivo)*
- *(Además de `.env` e `inputs/`, excluidos por `.gitignore`.)*

---

## 5. Cronograma y Próximos Hitos (desde el 19/12/2026)

| Ventana | Estado / Enfoque | Entregables clave |
| :--- | :--- | :--- |
| **27/11 – 30/11** | Completado | Setup inicial del entorno, Pydantic + `pytest` base, Docker. |
| **01/12 – 16/12** | Completado (verificar PE3) | Inicio FDE (02/12), Final UTN (16/12), **PE1** lista (`8249d52`), **PE2** lista (`git tag pe2`). **Confirmar estado de PE3** (RAG híbrido + permisos por rol en ChromaDB indexando `data/synthetic/rag_chunks.jsonl`). |
| **17/12 – 24/12** | **Ventana actual (full-time)** | Cerrar **PE3** (si falta) + **PE4** (agente LangGraph + servidor MCP + aprobación humana HITL + diagrama Mermaid) + primer módulo custom en **Odoo 17/18**. |
| **25/12 – 29/12** | Pausa total | Vacaciones. |
| **30/12 – 22/01** | Full-time | **PE5** (adaptador datos sucios + OAuth2/scopes + webhook/WhatsApp), **PE6** (`golden_dataset.json` + `run_evals.py` + juez LLM + A/B), **PE7** (8 ataques red team + PII + auditoría JSONL + Ley 25.326), **PE8** (`git tag pe8`: FastAPI + Redis + Docker Compose 2 redes + CI/CD + nube + `trace_id` + posmortem), **PE9** (kit de traspaso + ROI sobre 20 consultas + runbook probado), **PE10** (`git tag final`: dossier + demo + defensa técnica). |

---

## 6. Checklist para Retomar en la Otra Notebook

### 1. Sincronizar el repo y levantar el entorno (PowerShell)

```powershell
# Clonar (si es la primera vez) o actualizar
git clone https://github.com/Perez-Alvaro/fde-path.git
cd fde-path
# Si ya estaba clonado:
# git pull origin main
# git fetch --tags

# Entorno virtual y dependencias
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
Copy-Item .env.example .env
# Completar .env con las claves reales fuera de Git (NO commitear .env)

# Infraestructura local (PostgreSQL + Redis)
docker compose -f infra/docker-compose.yml up -d

# Verificar tests y motor
.\.venv\Scripts\pytest.exe -v tests/
.\.venv\Scripts\python.exe src/motor.py --demo-error
```

*(Nota: si se va a usar `inputs/` o el modelo local `Gemma 4`, copiar `inputs/` de forma segura fuera de Git y consultar `propuestas/handoff_llm_local_gemma.md` para Docker Model Runner / vLLM.)*

### 2. Prompt listo para iniciar la nueva conversación

```text
Actuá como mi copiloto técnico y de organización en este workspace (fde-path).
Leé primero propuestas/handoff_contexto_fde.md (y si vamos a tocar modelos locales/privacidad, también propuestas/handoff_llm_local_gemma.md).
Respetá las reglas de trabajo indicadas ahí (especialmente guiarme sin resolver todo de golpe cuando practique código base a mano).
Confirmame que tomaste el contexto y decime el estado actual del repo y el próximo paso concreto para avanzar hoy.
```
