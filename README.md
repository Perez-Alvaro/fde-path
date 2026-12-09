# Forward Deployed Engineer Path (`fde-path`)

Repositorio de práctica y desarrollo del caso integrador **Digitalización y Control de Partes de Personal con IA + RAG**.

## Estructura del repositorio

- `src/contracts/`: Contratos de datos en **Pydantic v2** (`PartePersonalContrato`, `RegistroDiario`, `RagChunkContrato`, `LLMUsage`, `LLMResponse`).
- `src/cache/`: Gestor de caché en Redis (`CacheManager`) con claves SHA-256 normalizadas, versionado, TTL y manejo fail-open.
- `src/services/`: Servicios de inferencia (`get_completion`) integrados con caché Redis y cálculo de costos.
- `src/synthetic/`: Generador determinístico de partes ficticios y chunks listos para indexación RAG.
- `data/synthetic/`: Fixtures sintéticos generados (`partes_ficticios.json` y `rag_chunks.jsonl`).
- `tests/`: Pruebas automatizadas con `pytest`.
- `infra/`: Configuración de infraestructura local (`docker-compose.yml` con PostgreSQL y Redis).
- `practice/`: Scripts de verificación y ejercicios por módulo.
- `propuestas/` y `teorico/`: Documentación comercial, plantillas y material teórico.

## Comandos rápidos

Generar (o regenerar) los fixtures sintéticos:

```powershell
.\.venv\Scripts\python.exe -m src.synthetic.generar_partes
```

Ejecutar los tests automatizados:

```powershell
.\.venv\Scripts\pytest.exe -v
```

## Privacidad y datos

La carpeta `inputs/` está excluida mediante `.gitignore` para evitar que formularios o documentos originales con datos reales se suban al control de versiones. Todos los datos presentes en el repositorio son **100% sintéticos**.
