# Handoff — Investigación de LLM Local (Gemma 4), Hardware y Trade-off de Privacidad

**Fecha:** 2026-12-19  
**Repositorio:** `fde-path` (Digitalización y Control de Partes de Personal con IA + RAG + Odoo)  
**Propósito:** Retomar esta investigación y pasar a implementación desde otra notebook con todo el contexto consolidado.

---

## 1. Contexto del Caso de Uso en el Repo

- **Objetivo del proyecto:** extraer y validar datos estructurados de partes de personal quincenales (`SFI-PD-001`) hacia contratos **Pydantic v2** (`PartePersonalContrato`, `RegistroDiario`, horas normales/extra/nocturnas y abreviaturas `F.T.`, `F.C.`, `F.N.T.`, `T.T.`), más **RAG** (`RagChunkContrato`: `parte_resumen`, `novedad_diaria`, `glosario_abreviaturas`) y futura integración con **LangGraph / ChromaDB / Odoo**.
- **Archivos clave:**
  - `README.md` — resumen del proyecto y comandos.
  - `src/contracts/parte_personal.py` — esquema Pydantic v2 objetivo.
  - `src/services/llm_service.py` — servicio actual simulado con caché Redis (`CacheManager` en `src/cache/redis_cache.py`).
  - `infra/docker-compose.yml` — PostgreSQL 16 + Redis 7 (+ Odoo 17.0 comentado).
  - `requirements.txt` — ya incluye `httpx>=0.27.0`, `pydantic>=2.7.0`, `redis>=5.0.0`, y tiene comentados `langgraph>=0.2.0` y `chromadb>=0.5.0`.
  - `.env.example` — placeholders para `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`.
- **Principios de diseño FDE:**
  - Cálculos determinísticos en Python/Pydantic (el LLM extrae/clasifica).
  - Human-in-the-Loop (HITL) antes de confirmar acciones en el ERP.
  - Privacidad: la carpeta `inputs/` está en `.gitignore`; todo dato versionado es 100% sintético.

---

## 2. Modelos Relevados en `https://gemma.ai/models/`

### Familia principal: **Gemma 4** (Apache 2.0, 140+ idiomas, *function calling* nativo, modo *Thinking/Reasoning*, checkpoints QAT oficiales)

| Modelo | Parámetros | Contexto | Modalidades | Memoria BF16 | Memoria SFP8 | Memoria Q4_0 | Uso típico |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Gemma 4 E2B** | 2.3B ef. (5.1B total c/ PLE) | 128K | Texto, Imagen, Audio, Video | 11.4 GB | 5.7 GB | **2.9 GB** | Móvil / Edge / CPU |
| **Gemma 4 E4B** | 4.5B ef. (8B total c/ PLE) | 128K | Texto, Imagen, Audio, Video | 17.9 GB | 8.9 GB | **4.5 GB** | Laptop / GPU 8 GB (MVP recomendado) |
| **Gemma 4 12B** | 11.95B (Unified) | 256K | Texto, Imagen, Audio, Video | 26.7 GB | 13.4 GB | **6.7 GB** | GPU 12–16 GB (óptimo calidad/costo) |
| **Gemma 4 26B A4B** | 25.2B / 3.8B activos (MoE) | 256K | Texto, Imagen, Video *(sin audio)* | 57.7 GB | 28.8 GB | **14.4 GB** | Servidor 24 GB+ (Q4) |
| **Gemma 4 31B** | 30.7B (Dense) | 256K | Texto, Imagen, Video *(sin audio)* | 69.9 GB | 34.9 GB | **17.5 GB** | Servidor 24–80 GB |

*(Pesos base + ~20% overhead; **no incluye KV cache**.)*

### Modelos especializados útiles para `fde-path`
- **EmbeddingGemma 2** (740M total: 270M texto + 170M visión + 300M audio, 8K contexto, 768 dims MRL truncables, carga selectiva por modalidad) o **EmbeddingGemma v1** (300M, 2K contexto, solo texto) → ideales para **ChromaDB** local.
- **FunctionGemma** (270M, Gemma 3, texto) → *function calling* liviano para fine-tuning de agentes.

---

## 3. Instructivo de Docker (Rutas Oficiales)

`gemma.ai` no tiene una página `/deployment/docker/` propia, pero desde `gemma.ai/models/` (`google-gemma/awesome-gemma`) y `gemma.ai/deployment/google-cloud/` enlaza a dos rutas oficiales:

### A. Docker Model Runner (Windows / Docker Desktop 4.41+)
- Requisito GPU Windows: driver NVIDIA `576.57+` (o Qualcomm Adreno 6xx+).
- Activar en Docker Desktop: *Settings → AI → Enable Docker Model Runner* (+ *Enable GPU-backed inference*).
- En Linux: `sudo apt-get install docker-model-plugin`.
- Comandos:
  ```powershell
  docker pull ai/gemma4:latest          # o tags: e2b-q4_K_M, e4b-qat, 12b-qat, etc.
  docker model run ai/gemma4:latest
  docker model configure --context-size 8192 ai/gemma4:latest
  ```
- Expone API local compatible con OpenAI/Ollama (puerto por defecto del engine: `12434`).

### B. vLLM Oficial en Docker (Linux / WSL2 / Servidor con GPU)
- Imágenes: `vllm/vllm-openai:latest` (CUDA 12.9), `vllm/vllm-openai:latest-cu130` (CUDA 13.0), `vllm/vllm-openai-rocm:latest`, `vllm/vllm-openai-cpu:latest-x86_64`.
- Ejemplo base:
  ```bash
  docker run -itd --name gemma4 \
      --ipc=host --network host --shm-size 16G --gpus all \
      -v ~/.cache/huggingface:/root/.cache/huggingface \
      vllm/vllm-openai:latest \
          --model google/gemma-4-E4B-it \
          --max-model-len 32768 \
          --gpu-memory-utilization 0.90 \
          --host 0.0.0.0 --port 8000
  ```

---

## 4. Comparativa de Hardware y Estimación de Latencia

### Equipos analizados
1. **ThinkPad E14 (referencia):** Intel i5 10ma gen (4C/8T, 15W, sin AVX-512), 16 GB RAM DDR4, 256 GB M.2 SSD, **sin GPU dedicada**.
2. **Notebook principal (medida en esta sesión):** **Intel i7-11800H** (8C/16T), **39.69 GB RAM** (~20.1 GB libres al medir), **NVIDIA GeForce RTX 3070 Laptop GPU (8 GB VRAM, 6.89 GB libres al medir, driver `621.40`)**, **C: 220.8 GB libres** / D: 125.8 GB libres.

### Latencia estimada por caso de uso
*(Extracción JSON `PartePersonalContrato`: ~600 tokens salida + ~500–800 prompt. RAG corto: ~150–200 tokens salida.)*

| Modelo (`Q4`) | ThinkPad E14 (solo CPU) | Notebook i7 + RTX 3070 (8 GB VRAM) |
| :--- | :--- | :--- |
| **Gemma 4 E2B** (~2.9 GB) | 6–12 tok/s · JSON **~55–100 s** · RAG **~15–30 s** | 60–100+ tok/s · JSON **~6–10 s** · RAG **~1.5–3 s** |
| **Gemma 4 E4B** (~4.5 GB) | 3–6 tok/s · JSON **~105–205 s** · RAG **~30–60 s** | 40–70 tok/s · JSON **~9–16 s** · RAG **~2.5–4.5 s** |
| **Gemma 4 12B** (~6.7 GB) | 1–2 tok/s · JSON **~5–10 min** *(RAM al límite)* | 5–12 tok/s *(offload parcial)* · JSON **~50–120 s** |

- **Imágenes/PDF escaneados:** visión agrega ~10–40 s extra en CPU (ThinkPad) vs. ~1–3 s en RTX 3070.
- **Fine-tuning (QLoRA con Unsloth + TRL):**
  - ThinkPad E14: **no viable**.
  - Notebook i7 + RTX 3070 (8 GB): viable para `FunctionGemma 270M` y **muy justo** para `Gemma 4 E2B` (~8–10 GB VRAM pico con `batch_size=1`, `max_seq_length=1024–2048`, `gradient_checkpointing="unsloth"`). `Gemma 4 E4B` (~10–17 GB VRAM) y `31B` (~22–26 GB) conviene entrenarlos en **Colab / Kaggle (16–24 GB VRAM)**, exportar a **GGUF (`q4_k_m`)** y correrlos localmente.
- **Decisión:** usar la **notebook i7 + RTX 3070** para inferencia local / demo / pruebas de QLoRA. La ThinkPad E14 solo conviene como cliente liviano o apuntando a API.

---

## 5. Confidencialidad en APIs (OpenAI / Anthropic) y Trade-off Arquitectónico

| Aspecto | OpenAI API | Anthropic Claude API |
| :--- | :--- | :--- |
| **Entrenamiento con tus datos** | **No, por defecto** (solo con *opt-in* explícito en `Data Controls`). | **No, por defecto** (*Commercial Terms of Service*). |
| **Retención por defecto** | Hasta **30 días** para monitoreo de abuso/seguridad; luego se elimina. | Hasta **30 días** máximo para monitoreo de abuso/operación. |
| **Zero Data Retention (ZDR)** | Disponible para cuentas elegibles/Enterprise bajo aprobación. | Disponible por acuerdo ZDR *(modelos frontera catalogados como *Covered Models* mantienen 30 días obligatorios y están excluidos de ZDR)*. |

### Trade-off recomendado para presentar / implementar
1. **MVP / mayoría de clientes (recomendado):** **API comercial + Pseudonimización local en Python**. Reemplazar `empleado_nombre`, `legajo` y PII por tokens reversibles (`EMP_001`) antes de llamar a la API y re-hidratar en PostgreSQL local al volver. Resultado: cero hardware extra, ~1–3 s de latencia, máxima precisión en JSON y sin exponer identidad de empleados.
2. **Híbrido:** embeddings/RAG en local (`EmbeddingGemma` + `ChromaDB`) + reglas determinísticas en Python + API anonimizada para extracción/razonamiento complejo.
3. **100% On-Premise (`Gemma 4 E4B` / `12B` en Docker):** justificado cuando existe requisito **legal/contractual estricto** de residencia de datos / *air-gapped* o ya se dispone de GPU.

*(Clave de ingeniería: `src/services/llm_service.py` debe usar un cliente compatible con `/v1/chat/completions` vía `httpx` configurable por `.env`, permitiendo alternar entre API comercial y `Gemma 4` local sin reescribir lógica.)*

---

## 6. Documentación Oficial de Referencia

- Modelos Gemma: <https://gemma.ai/models/> · <https://gemma.ai/models/gemma-4/>
- Despliegue Gemma: <https://gemma.ai/get-started/> · <https://gemma.ai/deployment/>
- Docker Model Runner: <https://docs.docker.com/ai/model-runner/> · <https://hub.docker.com/r/ai/gemma4>
- Receta vLLM + Docker: <https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html>
- Cookbooks / Awesome Gemma: <https://github.com/google-gemma/awesome-gemma> · <https://github.com/google-gemma/cookbook>
- Privacidad OpenAI API: <https://openai.com/enterprise-privacy> · <https://platform.openai.com/docs/guides/your-data>
- Privacidad Anthropic API: <https://www.anthropic.com/legal/commercial-terms> · <https://docs.anthropic.com>

---

## 7. Próximos Pasos al Retomar

1. **Definir modo de operación en `.env`:** elegir proveedor (`local_gemma` con Docker Model Runner / vLLM o `openai` / `anthropic` con pseudonimización).
2. **Refactorizar `src/services/llm_service.py`:** reemplazar la simulación por llamada HTTP real OpenAI-compatible con `httpx`, manteniendo intacto el `CacheManager` de Redis y agregando hook opcional de pseudonimización/re-hidratación.
3. **Confirmar formato de entrada real (`inputs/`):** texto extraído vs. imágenes/PDFs escaneados.
4. **Conectar RAG local (siguiente fase):** descomentar `chromadb` en `requirements.txt` e indexar `data/synthetic/rag_chunks.jsonl` con `EmbeddingGemma` (o API de embeddings).
5. **Solo si hace falta:** evaluar fine-tuning QLoRA (Unsloth + TRL) usando `data/synthetic/partes_ficticios.json` si `Gemma 4 E2B/E4B` falla en el mapeo estricto a `PartePersonalContrato`.
