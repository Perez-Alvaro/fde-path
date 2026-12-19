# Handoff de contexto — `fde-path`

> Documento para retomar el proyecto y el contexto de esta conversación en otra notebook.  
> **Última actualización:** 2026-12-19  
> **Rama / Commit base:** `main` @ `9a3caf5` (`feat(pe2): separar prompts system/user, guard de precios y KPIs por separado`)

---

## 1. Resumen del proyecto y estado actual

- **Proyecto:** `fde-path` — Sistema de IA agéntica y procesamiento determinístico para la **Digitalización y Control de Partes de Personal (`SFI-PD-001`)**, con salida en Excel de 3 hojas (`.xlsx`) + CSV de 23 columnas, validación **Pydantic v2** y control humano (*Human-in-the-Loop*).
- **Últimos commits en `main`:**
  - `9a3caf5` — `feat(pe2): separar prompts system/user, guard de precios y KPIs por separado`
  - `e1a880b` — `feat(pe2): motor LLM base con Anthropic, validacion Pydantic y evaluacion`
  - `8249d52` — `pre entrega 1 lista`
  - `18cdf91` — `chore: initial dev environment setup for Python, FastAPI, pytest, and Docker`
- **Estado de tests:** `40 passed in 16.47s` (`.\.venv\Scripts\pytest.exe -q`).

---

## 2. Qué se hizo en esta conversación

1. **Diseño e iteración del patrón de caché LLM en Redis**
   - Normalización de prompts (`" ".join(prompt.strip().lower().split())`) y generación de clave determinística **SHA-256** sobre JSON ordenado (`prompt`, `model`, `temperature`, `schema_version`).
   - Cálculo de costos en USD por millón de tokens diferenciando entrada y salida (`input_tokens` / `output_tokens`).
   - Expiración explícita con TTL vía `setex` e inspección mediante `redis.ttl(key)`.
   - Validación empírica de `MISS` / `HIT` con aserciones explícitas, medición de latencia con `time.perf_counter()` y prueba controlada de expiración con TTL corto.

2. **Implementación integrada en el repositorio**
   - **`src/contracts/llm.py`**: contratos Pydantic v2 `LLMUsage` (`prompt_tokens >= 0`, `completion_tokens >= 0`) y `LLMResponse` (`content` y `model` con `min_length=1`, tokens y `cost >= 0.0`, `cached: bool = False`).
   - **`src/cache/redis_cache.py`** (y `src/cache/__init__.py`): `CacheManager`, tabla `PRICING`, `calculate_cost(...)`, `healthcheck()`, `get_ttl()`, `get_cached_response()`, `set_response()`, lectura de `REDIS_*` desde entorno (o inyección de cliente `redis_client`) y comportamiento *fail-open* ante `redis.RedisError` o JSON/payload inválido.
   - **`tests/test_llm_cache.py`**: suite unitaria usando `fakeredis.FakeRedis(decode_responses=True)` cubriendo contratos, validación de TTL (`> 0`), normalización y versionado de claves, costos, `MISS`/`HIT` con latencia, expiración controlada y *fail-open*.
   - **`infra/docker-compose.yml`**: servicio `redis:7-alpine` (`fde_redis`) con AOF (`--appendonly yes`), volumen `redisdata` y `healthcheck` (`redis-cli ping`).
   - **`.env.example`**: variables `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB` y `REDIS_CACHE_TTL` (sin valores reales ni secretos).
   - **`requirements.txt`**: `redis>=5.0.0` y `fakeredis>=2.23.0` activos.

3. **Evolución posterior ya commiteada en `main`**
   - Se incorporó el motor real de PE2 (`src/motor.py`, `src/evaluar_pe2.py`, `src/prompts/system_extraccion_parte.txt`, `src/prompts/user_extraccion_parte.txt`, `src/exporters/excel_exporter.py` y `tests/test_motor_pe2.py`).
   - El servicio inicial simulado `src/services/llm_service.py` fue retirado en commits posteriores, pero `src/cache/redis_cache.py`, `src/contracts/llm.py` y `tests/test_llm_cache.py` siguen presentes y pasando en la suite actual.

---

## 3. Estructura vigente del repositorio

```text
fde-path/
├── .env.example                       # Variables de entorno (sin secretos)
├── .gitignore                         # Excluye .env, .venv, inputs/, infra/pgdata/
├── pyproject.toml                     # Configuración de pytest
├── requirements.txt                   # Dependencias (Python 3.12)
├── infra/
│   └── docker-compose.yml             # PostgreSQL + Redis local
├── data/synthetic/                    # Fixtures sintéticos (JSON, JSONL, XLSX, CSV)
├── src/
│   ├── motor.py                       # Motor LLM (PE2) con abstracción ProveedorLLM
│   ├── evaluar_pe2.py                 # Evaluación PE2 + métricas (tokens, costo, latencia)
│   ├── cache/
│   │   ├── __init__.py
│   │   └── redis_cache.py             # CacheManager + PRICING + calculate_cost
│   ├── contracts/
│   │   ├── __init__.py
│   │   ├── llm.py                     # LLMUsage, LLMResponse
│   │   └── parte_personal.py          # Contratos de dominio PE1/PE2 + Export 23 cols
│   ├── exporters/
│   │   ├── __init__.py
│   │   └── excel_exporter.py          # Exportación Excel 3 hojas (.xlsx) + CSV
│   ├── prompts/
│   │   ├── system_extraccion_parte.txt
│   │   └── user_extraccion_parte.txt
│   └── synthetic/
│       ├── __init__.py
│       └── generar_partes.py          # Generador determinístico de datos sintéticos
├── tests/
│   ├── test_llm_cache.py              # Tests de contratos LLM, caché Redis, TTL y fail-open
│   ├── test_motor_pe2.py              # Tests del motor PE2
│   └── test_parte_personal_contrato.py # Tests del contrato de partes de personal
└── teorico/                           # Documentación PE1, workflows y guion PO
```

---

## 4. Decisiones técnicas y convenciones clave

- **Entorno y contratos:** Python 3.12 + **Pydantic v2** con validaciones estrictas en contratos de entrada, salida y caché.
- **Tests offline y determinísticos:** las pruebas de caché usan `fakeredis` para no depender de Docker encendido.
- **Privacidad y secretos:** `inputs/` y `.env` están excluidos en `.gitignore`. Nunca commitear API keys reales ni documentos originales. Todos los datos del repositorio son **100% sintéticos**.
- **Abstracción multi-proveedor:** `src/motor.py` usa `ProveedorLLM` para cambiar entre Anthropic (default), OpenAI, Gemini, Groq o LLM local en Docker (`LOCAL_LLM_BASE_URL`) vía `.env`.
- **Tolerancia a fallos:** `CacheManager` opera en modo *fail-open* (ante errores de Redis o entradas corruptas, registra `warning` y continúa el flujo sin romper la aplicación).

---

## 5. Checklist para retomar en la otra notebook

> **Importante:** `.env`, `inputs/` y los archivos sin seguimiento (`FDE_PE2_Perez_Alvaro.pdf`, `propuestas/`) **no** se sincronizan automáticamente por Git. Si los necesitás en la otra notebook, copialos manualmente por un medio seguro.

En **Windows PowerShell**:

```powershell
# 1. Clonar o actualizar el repositorio
git pull origin main

# 2. Crear entorno virtual e instalar dependencias
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# 3. Crear .env desde la plantilla y cargar tus credenciales/configuración manualmente
Copy-Item .env.example .env
# (Editar .env con tus API keys reales: ANTHROPIC_API_KEY / OPENAI_API_KEY / etc.)

# 4. (Opcional) Levantar PostgreSQL + Redis local en Docker
docker compose --env-file .env -f infra/docker-compose.yml up -d

# 5. Validar toda la suite de tests
.\.venv\Scripts\pytest.exe -v tests/
```

---

## 6. Próximos pasos sugeridos

1. **Integrar `CacheManager` en `src/motor.py`** (si se quiere caché Redis activa sobre las llamadas reales del motor PE2) y **unificar la tabla de precios** entre `PRECIOS_POR_MILLON_TOKENS` (`src/motor.py`) y `PRICING` (`src/cache/redis_cache.py`) para evitar duplicación y desfasajes de tarifas.
2. **Avanzar a la siguiente fase:**
   - Pipeline **RAG** sobre `data/synthetic/rag_chunks.jsonl` (por ejemplo con ChromaDB).
   - Exposición vía **FastAPI**.
   - Orquestación con **LangGraph** + aprobación humana (*Human-in-the-Loop*).

---

## 7. Prompt sugerido para retomar en una nueva conversación

```text
Lee HANDOFF.md y README.md para retomar el contexto del repositorio fde-path.
Confirma el estado actual (git status y pytest) antes de proponer o editar código.
Hoy quiero continuar con: [definir tarea, ej. integrar CacheManager en src/motor.py o iniciar el módulo RAG].
```
