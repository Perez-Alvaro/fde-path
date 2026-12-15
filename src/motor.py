
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any, Optional, Protocol

# Permite ejecutar tanto `python src/motor.py` como `python -m src.motor`
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import anthropic
import openai
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

from src.contracts.parte_personal import (
    CategoriaParte,
    ConvenioTipo,
    DiagramaTrabajo,
    Entrada,
    ErrorEstructuradoMotor,
    RolTitular,
    Salida,
)

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_PATH = _REPO_ROOT / "src" / "prompts" / "system_extraccion_parte.txt"
USER_PROMPT_PATH = _REPO_ROOT / "src" / "prompts" / "user_extraccion_parte.txt"
DEFAULT_ANTHROPIC_MODEL = "claude-haiku-4-5-20251001"

# Precios publicados (USD por 1M de tokens: entrada, salida)
PRECIOS_POR_MILLON_TOKENS: dict[str, tuple[float, float]] = {
    # Locales (Docker Model Runner / vLLM / Ollama) -> costo $0
    "ai/gemma4:e4b-qat": (0.0, 0.0),
    "ai/gemma4:latest": (0.0, 0.0),
    "ai/gemma4:12b-qat": (0.0, 0.0),
    "gemma4": (0.0, 0.0),
    # Anthropic Claude Haiku (referencia publicada)
    "claude-haiku-4-5": (1.00, 5.00),
    "claude-haiku-4-5-20251001": (1.00, 5.00),
    "claude-3-5-haiku-latest": (0.80, 4.00),
    "claude-3-5-haiku-20241022": (0.80, 4.00),
    "claude-sonnet-4-20250514": (3.00, 15.00),
    # OpenAI / Gemini / Groq (referencia publicada)
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4.1-nano": (0.10, 0.40),
    "gpt-5-nano": (0.05, 0.40),
    "gpt-4o": (2.50, 10.00),
    "gemini-2.5-flash": (0.15, 0.60),
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "llama-3.3-70b-versatile": (0.59, 0.79),
}

_PLACEHOLDER_PATTERNS = ("placeholder", "replace-me", "change_me", "your_", "sk-ant-placeholder")


class ConfiguracionProveedorError(RuntimeError):
    """Se lanza cuando falta una API key o configuración válida para el proveedor elegido."""


class PrecioModeloDesconocidoError(ValueError):
    """Se lanza cuando un modelo pago/cloud no tiene tarifa cargada en PRECIOS_POR_MILLON_TOKENS."""


class RespuestaCrudaLLM(BaseModel):
    """Respuesta cruda normalizada entre distintos proveedores LLM."""

    texto: str
    tokens_entrada: int
    tokens_salida: int
    modelo: str
    proveedor: str


class ProveedorLLM(Protocol):
    """Interfaz común para intercambiar proveedores (local/OpenAI/Gemini/Groq/Anthropic)."""

    nombre_proveedor: str
    nombre_modelo: str
    sin_costo_directo: bool

    def generar(self, system_prompt: str, user_prompt: str) -> RespuestaCrudaLLM:
        """Envía prompts separados (system + user) al modelo y retorna texto crudo + usage."""
        ...


def cargar_plantilla_prompt(path: Path = USER_PROMPT_PATH) -> str:
    """Lee una plantilla de prompt desde disco (separada del código del motor)."""
    return path.read_text(encoding="utf-8")


def cargar_plantillas_prompt(
    system_path: Path = SYSTEM_PROMPT_PATH,
    user_path: Path = USER_PROMPT_PATH,
) -> tuple[str, str]:
    """Lee las plantillas separadas de sistema (reglas) y usuario (datos del parte)."""
    return cargar_plantilla_prompt(system_path), cargar_plantilla_prompt(user_path)


def limpiar_json_crudo(texto: str) -> str:
    """Elimina envoltorios Markdown ```json ... ``` si un modelo local los incluye."""
    limpio = texto.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", limpio, flags=re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return limpio


def calcular_costo_usd(
    modelo: str,
    tokens_entrada: int,
    tokens_salida: int,
    *,
    sin_costo_directo: bool = False,
) -> tuple[float, float]:
    """Calcula (costo_real_usd, costo_equivalente_gpt4o_mini_usd); falla si falta tarifa cloud."""
    p_in_ref, p_out_ref = PRECIOS_POR_MILLON_TOKENS["gpt-4o-mini"]
    costo_ref = round(
        (tokens_entrada / 1_000_000) * p_in_ref + (tokens_salida / 1_000_000) * p_out_ref,
        6,
    )
    if sin_costo_directo:
        return 0.0, costo_ref

    if modelo not in PRECIOS_POR_MILLON_TOKENS:
        logger.error("Modelo '%s' sin tarifa publicada en PRECIOS_POR_MILLON_TOKENS.", modelo)
        raise PrecioModeloDesconocidoError(
            f"El modelo '{modelo}' no tiene precio publicado en PRECIOS_POR_MILLON_TOKENS. "
            "Cargá su tarifa por 1M de tokens antes de medir costos."
        )

    p_in, p_out = PRECIOS_POR_MILLON_TOKENS[modelo]
    costo_real = round(
        (tokens_entrada / 1_000_000) * p_in + (tokens_salida / 1_000_000) * p_out,
        6,
    )
    return costo_real, costo_ref


def _extraer_campos_fallidos(error: Exception) -> list[str]:
    """Extrae nombres legibles de campos fallidos desde ValidationError o JSONDecodeError."""
    if isinstance(error, ValidationError):
        campos = []
        for err in error.errors():
            loc = ".".join(str(p) for p in err.get("loc", ())) or "raiz"
            campos.append(f"{loc}: {err.get('msg', 'valor inválido')}")
        return campos
    if isinstance(error, json.JSONDecodeError):
        return [f"json_sintaxis: {error.msg} (línea {error.lineno}, col {error.colno})"]
    return [f"desconocido: {error}"]


class ProveedorOpenAICompatible:
    """Adaptador para APIs compatibles con OpenAI (Docker Gemma 4 local, OpenAI, Gemini, Groq)."""

    def __init__(
        self,
        *,
        nombre_proveedor: str,
        nombre_modelo: str,
        api_key: str,
        base_url: Optional[str] = None,
        sin_costo_directo: bool = False,
        timeout_s: float = 60.0,
    ) -> None:
        self.nombre_proveedor = nombre_proveedor
        self.nombre_modelo = nombre_modelo
        self.sin_costo_directo = sin_costo_directo
        self._client = openai.OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_s,
            max_retries=0,
        )

    def generar(self, system_prompt: str, user_prompt: str) -> RespuestaCrudaLLM:
        kwargs: dict[str, Any] = {
            "model": self.nombre_modelo,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.0,
        }
        if self.nombre_proveedor in {"openai", "local", "groq", "gemini"}:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            resp = self._client.chat.completions.create(**kwargs)
        except openai.BadRequestError:
            # Algunos backends locales no soportan response_format json_object
            kwargs.pop("response_format", None)
            resp = self._client.chat.completions.create(**kwargs)

        texto = (resp.choices[0].message.content or "").strip() if resp.choices else ""
        uso = getattr(resp, "usage", None)
        tokens_in = int(getattr(uso, "prompt_tokens", 0) or 0)
        tokens_out = int(getattr(uso, "completion_tokens", 0) or 0)
        return RespuestaCrudaLLM(
            texto=texto,
            tokens_entrada=tokens_in,
            tokens_salida=tokens_out,
            modelo=self.nombre_modelo,
            proveedor=self.nombre_proveedor,
        )


class ProveedorAnthropic:
    """Adaptador oficial para Anthropic Claude."""

    def __init__(
        self,
        *,
        api_key: str,
        nombre_modelo: str = DEFAULT_ANTHROPIC_MODEL,
        timeout_s: float = 60.0,
    ) -> None:
        self.nombre_proveedor = "anthropic"
        self.nombre_modelo = nombre_modelo
        self.sin_costo_directo = False
        self._client = anthropic.Anthropic(api_key=api_key, timeout=timeout_s, max_retries=0)

    def generar(self, system_prompt: str, user_prompt: str) -> RespuestaCrudaLLM:
        resp = self._client.messages.create(
            model=self.nombre_modelo,
            max_tokens=2048,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        partes_texto = [
            getattr(b, "text", "") for b in resp.content if getattr(b, "type", "") == "text"
        ]
        texto = "\n".join(partes_texto).strip()
        uso = getattr(resp, "usage", None)
        tokens_in = int(getattr(uso, "input_tokens", 0) or 0)
        tokens_out = int(getattr(uso, "output_tokens", 0) or 0)
        return RespuestaCrudaLLM(
            texto=texto,
            tokens_entrada=tokens_in,
            tokens_salida=tokens_out,
            modelo=self.nombre_modelo,
            proveedor=self.nombre_proveedor,
        )


def _es_key_valida(valor: Optional[str]) -> bool:
    if not valor:
        return False
    low = valor.strip().lower()
    return bool(low) and not any(p in low for p in _PLACEHOLDER_PATTERNS)


def _validar_tarifa_modelo_cloud(modelo: str) -> str:
    if modelo not in PRECIOS_POR_MILLON_TOKENS:
        raise ConfiguracionProveedorError(
            f"El modelo cloud '{modelo}' no tiene precio publicado en PRECIOS_POR_MILLON_TOKENS."
        )
    return modelo


def crear_proveedor_desde_env() -> ProveedorLLM:
    """Construye el proveedor LLM desde variables de entorno (default: anthropic)."""
    load_dotenv(_REPO_ROOT / ".env", override=False)
    provider = (os.getenv("LLM_PROVIDER") or "anthropic").strip().lower()

    if provider == "local":
        return ProveedorOpenAICompatible(
            nombre_proveedor="local",
            nombre_modelo=(os.getenv("LLM_MODEL") or "ai/gemma4:e4b-qat").strip(),
            api_key=(os.getenv("LOCAL_LLM_API_KEY") or "local-no-key").strip(),
            base_url=(
                os.getenv("LOCAL_LLM_BASE_URL") or "http://localhost:12434/engines/llama.cpp/v1"
            ).strip(),
            sin_costo_directo=True,
        )

    if provider == "gemini":
        key = os.getenv("GEMINI_API_KEY")
        if not _es_key_valida(key):
            raise ConfiguracionProveedorError("Falta GEMINI_API_KEY válida en el entorno (.env).")
        modelo = _validar_tarifa_modelo_cloud((os.getenv("LLM_MODEL") or "gemini-2.5-flash-lite").strip())
        return ProveedorOpenAICompatible(
            nombre_proveedor="gemini",
            nombre_modelo=modelo,
            api_key=key.strip(),
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            sin_costo_directo=False,
        )

    if provider == "groq":
        key = os.getenv("GROQ_API_KEY")
        if not _es_key_valida(key):
            raise ConfiguracionProveedorError("Falta GROQ_API_KEY válida en el entorno (.env).")
        modelo = _validar_tarifa_modelo_cloud((os.getenv("LLM_MODEL") or "llama-3.3-70b-versatile").strip())
        return ProveedorOpenAICompatible(
            nombre_proveedor="groq",
            nombre_modelo=modelo,
            api_key=key.strip(),
            base_url="https://api.groq.com/openai/v1",
            sin_costo_directo=False,
        )

    if provider == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not _es_key_valida(key):
            raise ConfiguracionProveedorError("Falta OPENAI_API_KEY válida en el entorno (.env).")
        modelo = _validar_tarifa_modelo_cloud((os.getenv("LLM_MODEL") or "gpt-4o-mini").strip())
        return ProveedorOpenAICompatible(
            nombre_proveedor="openai",
            nombre_modelo=modelo,
            api_key=key.strip(),
            base_url=os.getenv("OPENAI_BASE_URL") or None,
            sin_costo_directo=False,
        )

    if provider == "anthropic":
        key = os.getenv("ANTHROPIC_API_KEY")
        if not _es_key_valida(key):
            raise ConfiguracionProveedorError(
                "Falta ANTHROPIC_API_KEY válida en el entorno (.env)."
            )
        modelo = _validar_tarifa_modelo_cloud((os.getenv("LLM_MODEL") or DEFAULT_ANTHROPIC_MODEL).strip())
        return ProveedorAnthropic(
            api_key=key.strip(),
            nombre_modelo=modelo,
        )

    raise ConfiguracionProveedorError(
        f"LLM_PROVIDER '{provider}' no soportado. Use: local, gemini, groq, openai o anthropic."
    )


def _mapear_error_api(exc: Exception) -> ErrorEstructuradoMotor:
    """Traduce excepciones de red/cuota/autenticación/tarifa a ErrorEstructuradoMotor."""
    if isinstance(exc, PrecioModeloDesconocidoError):
        return ErrorEstructuradoMotor(tipo="pricing_error", mensaje=str(exc))
    if isinstance(exc, ConfiguracionProveedorError):
        return ErrorEstructuradoMotor(tipo="config_error", mensaje=str(exc))
    if isinstance(exc, (openai.RateLimitError, anthropic.RateLimitError)):
        return ErrorEstructuradoMotor(
            tipo="rate_limit",
            mensaje="Límite de uso / cuota excedida en el proveedor LLM.",
            detalle_tecnico=str(exc),
        )
    if isinstance(exc, (openai.APITimeoutError, anthropic.APITimeoutError)):
        return ErrorEstructuradoMotor(
            tipo="timeout",
            mensaje="Tiempo de espera agotado al consultar el proveedor LLM.",
            detalle_tecnico=str(exc),
        )
    if isinstance(exc, (openai.APIConnectionError, anthropic.APIConnectionError)):
        return ErrorEstructuradoMotor(
            tipo="connection_error",
            mensaje=(
                "No se pudo conectar con el proveedor LLM. Si usás modo local, verificá que "
                "Docker Desktop y Docker Model Runner (ai/gemma4) estén activos."
            ),
            detalle_tecnico=str(exc),
        )
    if isinstance(exc, (openai.AuthenticationError, anthropic.AuthenticationError)):
        return ErrorEstructuradoMotor(
            tipo="auth_error",
            mensaje="Credencial inválida o rechazada por el proveedor LLM.",
            detalle_tecnico=str(exc),
        )
    return ErrorEstructuradoMotor(
        tipo="api_error",
        mensaje="Error inesperado del proveedor LLM.",
        detalle_tecnico=str(exc),
    )


def _armar_respuesta_error(
    error: ErrorEstructuradoMotor,
    *,
    modelo: str,
    proveedor: str,
    tokens_in: int,
    tokens_out: int,
    latencia_ms: float,
    intentos: int,
    sin_costo_directo: bool,
) -> dict[str, Any]:
    """Serializa un error estructurado asegurando que nunca oculte falta de tarifa."""
    try:
        costo_real, costo_ref = calcular_costo_usd(
            modelo, tokens_in, tokens_out, sin_costo_directo=sin_costo_directo
        )
    except PrecioModeloDesconocidoError:
        costo_real, costo_ref = 0.0, 0.0
    return {
        "error": error.model_dump(mode="json"),
        "tokens": {"tokens_entrada": tokens_in, "tokens_salida": tokens_out},
        "costo_usd": costo_real,
        "costo_equivalente_gpt4o_mini_usd": costo_ref,
        "latencia_ms": latencia_ms,
        "intentos": intentos,
        "modelo": modelo,
        "proveedor": proveedor,
    }


def motor(
    entrada: Entrada,
    *,
    proveedor: Optional[ProveedorLLM] = None,
    system_prompt_path: Path = SYSTEM_PROMPT_PATH,
    user_prompt_path: Path = USER_PROMPT_PATH,
) -> dict[str, Any]:
    """Ejecuta el motor LLM real con prompts system/user separados, Salida y 1 reintento."""
    inicio = time.perf_counter()
    tokens_in_total = 0
    tokens_out_total = 0
    modelo_usado = "desconocido"
    proveedor_usado = "desconocido"
    sin_costo_directo = False

    try:
        llm = proveedor or crear_proveedor_desde_env()
        modelo_usado = llm.nombre_modelo
        proveedor_usado = llm.nombre_proveedor
        sin_costo_directo = llm.sin_costo_directo
        # Falla temprano si el modelo pago no tiene tarifa cargada
        calcular_costo_usd(modelo_usado, 0, 0, sin_costo_directo=sin_costo_directo)
        system_prompt, user_template = cargar_plantillas_prompt(system_prompt_path, user_prompt_path)
    except Exception as exc:
        latencia_ms = round((time.perf_counter() - inicio) * 1000, 1)
        return _armar_respuesta_error(
            _mapear_error_api(exc),
            modelo=modelo_usado,
            proveedor=proveedor_usado,
            tokens_in=0,
            tokens_out=0,
            latencia_ms=latencia_ms,
            intentos=0,
            sin_costo_directo=True,
        )

    datos_entrada = entrada.model_dump(mode="json")
    user_prompt_base = user_template.format(**datos_entrada)
    user_prompt_actual = user_prompt_base
    campos_fallidos_previos: list[str] = []

    for intento in (1, 2):
        try:
            resp = llm.generar(system_prompt, user_prompt_actual)
        except (
            openai.APIError,
            anthropic.APIError,
            ConfiguracionProveedorError,
            PrecioModeloDesconocidoError,
            ConnectionError,
            TimeoutError,
        ) as exc:
            latencia_ms = round((time.perf_counter() - inicio) * 1000, 1)
            return _armar_respuesta_error(
                _mapear_error_api(exc),
                modelo=modelo_usado,
                proveedor=proveedor_usado,
                tokens_in=tokens_in_total,
                tokens_out=tokens_out_total,
                latencia_ms=latencia_ms,
                intentos=intento,
                sin_costo_directo=sin_costo_directo,
            )

        tokens_in_total += resp.tokens_entrada
        tokens_out_total += resp.tokens_salida
        json_limpio = limpiar_json_crudo(resp.texto)

        try:
            salida = Salida.model_validate_json(json_limpio)
            latencia_ms = round((time.perf_counter() - inicio) * 1000, 1)
            costo_real, costo_ref = calcular_costo_usd(
                modelo_usado,
                tokens_in_total,
                tokens_out_total,
                sin_costo_directo=sin_costo_directo,
            )
            return {
                "salida": salida.model_dump(mode="json"),
                "tokens": {
                    "tokens_entrada": tokens_in_total,
                    "tokens_salida": tokens_out_total,
                },
                "costo_usd": costo_real,
                "costo_equivalente_gpt4o_mini_usd": costo_ref,
                "latencia_ms": latencia_ms,
                "intentos": intento,
                "modelo": modelo_usado,
                "proveedor": proveedor_usado,
            }
        except (ValidationError, json.JSONDecodeError) as exc:
            campos_fallidos_previos = _extraer_campos_fallidos(exc)
            logger.warning(
                "Intento %d falló validación en campos %s",
                intento,
                campos_fallidos_previos,
            )
            if intento == 1:
                user_prompt_actual = (
                    f"{user_prompt_base}\n\n"
                    "CORRECCIÓN OBLIGATORIA (intento previo inválido):\n"
                    f"Fallaron exactamente estos campos/reglas: {campos_fallidos_previos}.\n"
                    f"Tu respuesta previa fue:\n{resp.texto}\n\n"
                    "Devolvé ÚNICAMENTE el JSON corregido cumpliendo el esquema Salida."
                )

    latencia_ms = round((time.perf_counter() - inicio) * 1000, 1)
    err = ErrorEstructuradoMotor(
        tipo="validation_error",
        mensaje="La salida del modelo no superó la validación Pydantic tras 1 reintento.",
        campos_fallidos=campos_fallidos_previos,
    )
    return _armar_respuesta_error(
        err,
        modelo=modelo_usado,
        proveedor=proveedor_usado,
        tokens_in=tokens_in_total,
        tokens_out=tokens_out_total,
        latencia_ms=latencia_ms,
        intentos=2,
        sin_costo_directo=sin_costo_directo,
    )


def _ejecutar_demo_error(ejemplo: Entrada) -> dict[str, Any]:
    """Ejecuta una demostración controlada de fallo de validación (tras 1 reintento) y error de API."""

    class _ProveedorInvalidoDemo:
        nombre_proveedor = "anthropic"
        nombre_modelo = DEFAULT_ANTHROPIC_MODEL
        sin_costo_directo = False

        def __init__(self) -> None:
            self._respuestas = [
                json.dumps(
                    {
                        "categoria": "parte_valido",
                        "resumen_interpretacion": "Jornada excedida simulada.",
                        "requiere_humano": False,
                        "confianza": 0.9,
                        "alertas_hitl": [],
                        "filas_diarias": [
                            {
                                "fecha": "2026-10-16",
                                "h_inicio": "08:00",
                                "h_hasta": "20:00",
                                "hs_trab": 30.0,
                                "e_50": 4.0,
                            }
                        ],
                    }
                ),
                "{json_malformado_sin_cierre",
            ]

        def generar(self, system_prompt: str, user_prompt: str) -> RespuestaCrudaLLM:
            return RespuestaCrudaLLM(
                texto=self._respuestas.pop(0),
                tokens_entrada=650,
                tokens_salida=95,
                modelo=self.nombre_modelo,
                proveedor=self.nombre_proveedor,
            )

    res_validacion = motor(ejemplo, proveedor=_ProveedorInvalidoDemo())
    res_api = motor(
        ejemplo,
        proveedor=ProveedorAnthropic(
            api_key="sk-ant-invalid-demo-key",
            nombre_modelo=DEFAULT_ANTHROPIC_MODEL,
        ),
    )
    return {
        "demo_error_validacion": res_validacion,
        "demo_error_api_anthropic": res_api,
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    parser = argparse.ArgumentParser(description="Motor LLM PE2 con validación Pydantic")
    parser.add_argument(
        "--demo-error",
        action="store_true",
        help="Ejecuta casos de error estructurado (validación Pydantic tras reintento + API Anthropic)",
    )
    args = parser.parse_args()

    ejemplo = Entrada(
        id_legajo="7104",
        apellido="Gómez",
        nombres="Martín Ezequiel",
        codigo_puesto="MEC",
        puesto="Técnico Mecánico Especializado",
        id_centro_coste="CC-1001",
        centro_coste="Taller Base Norte",
        convenio=ConvenioTipo.BASE,
        diagrama=DiagramaTrabajo.D14X7,
        titular_rol=RolTitular.OPERARIO,
        fecha_inicio_periodo=date(2026, 10, 16),
        fecha_fin_periodo=date(2026, 11, 15),
        texto_parte_crudo=(
            "Parte SFI-PD-001: 16/10/2026 trabajado de 08:00 a 20:00 (12 hs) en equipo EQ-101. "
            "17/10/2026 Franco Gozado."
        ),
    )
    resultado = _ejecutar_demo_error(ejemplo) if args.demo_error else motor(ejemplo)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
