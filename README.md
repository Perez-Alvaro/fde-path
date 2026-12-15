# Forward Deployed Engineer Path (`fde-path`)

Sistema de IA agéntica y procesamiento determinístico para la **Digitalización y Control de Partes de Personal (`SFI-PD-001`)**, generando un pipeline de **3 etapas en Excel (`.xlsx` de 3 hojas + CSV de 23 columnas)** con validación Pydantic v2 y control humano (*Human-in-the-Loop*).

> **Privacidad:** La carpeta `inputs/` está excluida mediante `.gitignore`. Todos los legajos, nombres, códigos de formulario (`SFI-PD-001`), equipos (`EQ-101`..`EQ-201`) y centros de coste incluidos en el repositorio son **100% sintéticos**.

## Estructura del repositorio

```text
fde-path/
├── .env.example                    # Variables de entorno (sin valores)
├── .gitignore                      # Excluye .env, .venv, inputs/ y datos locales
├── pyproject.toml                  # Configuración de pytest
├── requirements.txt                # Dependencias reproducibles (Python 3.12)
├── src/
│   ├── motor.py                    # Motor LLM (PE2): Entrada/Salida, medición, reintento y errores
│   ├── evaluar_pe2.py              # Evaluación de las 5 consultas PE2 + tabla de métricas
│   ├── contracts/parte_personal.py # Contratos Pydantic v2 (PE1/PE2 + Export 23 cols + Variables)
│   ├── prompts/                    # Plantillas de prompt separadas del código
│   │   ├── system_extraccion_parte.txt # Rol, reglas de negocio, seguridad HITL y esquema JSON
│   │   └── user_extraccion_parte.txt   # Datos de entrada y texto crudo en <parte_crudo>
│   ├── exporters/excel_exporter.py # Generador determinístico Excel 3 hojas (.xlsx) + CSV
│   ├── synthetic/generar_partes.py # Generador determinístico de fixtures y ejemplo Excel/CSV
│   └── cache/redis_cache.py        # Caché Redis opcional (Módulo 8 / extra)
├── data/synthetic/                 # Fixtures ficticios (JSON, JSONL, XLSX, CSV)
├── tests/                          # Suite automatizada pytest
├── infra/docker-compose.yml        # PostgreSQL + Redis local
└── teorico/                        # Documentación PE1, workflows y guion PO
```

## Cómo ejecutarlo desde un clon limpio

### 1. Crear entorno virtual e instalar dependencias

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
Copy-Item .env.example .env
```

### 2. Configurar un proveedor LLM (`Anthropic` por defecto)

El motor usa la abstracción `ProveedorLLM` para intercambiar proveedores desde variables de entorno sin modificar el código.

**Opción A — API Cloud: Anthropic (predeterminado) u OpenAI (recomendado PE2):**
En `.env` (con tu clave real):

```dotenv
LLM_PROVIDER=anthropic
LLM_MODEL=claude-haiku-4-5-20251001
ANTHROPIC_API_KEY=sk-ant-...
```

También podés usar **OpenAI** (`LLM_PROVIDER=openai`, `LLM_MODEL=gpt-4o-mini`, `OPENAI_API_KEY=...`), **Gemini** (`gemini-2.5-flash-lite`) o **Groq** (`llama-3.3-70b-versatile`).

**Opción B — LLM Local en Docker (costo `$0`, privado):**
Con **Docker Desktop** abierto (4.41+ con *Docker Model Runner* habilitado):

```powershell
docker model pull ai/gemma4:e4b-qat
docker model run ai/gemma4:e4b-qat
```

En `.env`:
```dotenv
LLM_PROVIDER=local
LLM_MODEL=ai/gemma4:e4b-qat
LOCAL_LLM_BASE_URL=http://localhost:12434/engines/llama.cpp/v1
LOCAL_LLM_API_KEY=local-no-key
```

### 3. Ejecutar el motor, evaluación PE2, generador y tests

```powershell
# Ejecutar motor PE2 sobre ejemplo sintético (llamada real)
.\.venv\Scripts\python.exe src/motor.py

# Demostrar manejo de errores estructurado (validación tras reintento + error de API)
.\.venv\Scripts\python.exe src/motor.py --demo-error

# Correr las 5 consultas PE2 y obtener tabla de tokens, costo USD y latencia ms
.\.venv\Scripts\python.exe -m src.evaluar_pe2 --export

# Regenerar datasets sintéticos + Excel 3 hojas + CSV
.\.venv\Scripts\python.exe -m src.synthetic.generar_partes

# Correr tests automatizados
.\.venv\Scripts\pytest.exe -v tests/
```
