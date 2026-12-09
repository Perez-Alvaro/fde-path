"""Gestor de caché en Redis para respuestas de LLM con claves SHA-256 y TTL."""

import hashlib
import json
import logging
import os
from typing import Optional

import redis
from dotenv import load_dotenv
from pydantic import ValidationError

from src.contracts.llm import LLMResponse, LLMUsage

load_dotenv()

logger = logging.getLogger(__name__)

# Precios simulados (USD por 1M tokens)
PRICING: dict[str, dict[str, float]] = {
    "gpt-4o": {"input": 5.0, "output": 15.0},
    "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
}


def calculate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
    pricing: Optional[dict[str, dict[str, float]]] = None,
) -> float:
    """Calcula el costo estimado en USD a partir de los tokens consumidos."""
    catalog = pricing or PRICING
    rates = catalog.get(model, {"input": 0.0, "output": 0.0})
    return (
        (input_tokens / 1_000_000) * rates["input"]
        + (output_tokens / 1_000_000) * rates["output"]
    )


class CacheManager:
    """Administra el almacenamiento en Redis de respuestas LLM serializadas en JSON."""

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: Optional[int] = None,
        ttl: Optional[int] = None,
        *,
        namespace: str = "llm_cache",
        schema_version: str = "v1",
        redis_client: Optional[redis.Redis] = None,
    ) -> None:
        resolved_host = host if host is not None else os.getenv("REDIS_HOST", "localhost")
        resolved_port = port if port is not None else int(os.getenv("REDIS_PORT", "6379"))
        resolved_db = db if db is not None else int(os.getenv("REDIS_DB", "0"))
        resolved_ttl = ttl if ttl is not None else int(os.getenv("REDIS_CACHE_TTL", "3600"))

        if resolved_ttl <= 0:
            raise ValueError(f"El TTL debe ser mayor a 0 segundos, se recibió: {resolved_ttl}")

        self.ttl = resolved_ttl
        self.namespace = namespace
        self.schema_version = schema_version
        self.redis = (
            redis_client
            if redis_client is not None
            else redis.Redis(
                host=resolved_host,
                port=resolved_port,
                db=resolved_db,
                decode_responses=True,
            )
        )

    def _generate_key(self, prompt: str, model: str, temperature: float) -> str:
        """Normaliza el prompt y genera un hash SHA-256 determinístico con versión de esquema."""
        normalized_prompt = " ".join(prompt.strip().lower().split())
        payload = json.dumps(
            {
                "prompt": normalized_prompt,
                "model": model,
                "temperature": float(temperature),
                "schema_version": self.schema_version,
            },
            sort_keys=True,
        )
        key_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return f"{self.namespace}:{key_hash}"

    def healthcheck(self) -> bool:
        """Verifica conectividad con Redis sin propagar errores de red."""
        try:
            return bool(self.redis.ping())
        except redis.RedisError as exc:
            logger.warning("Redis healthcheck falló: %s", exc)
            return False

    def get_ttl(self, prompt: str, model: str, temperature: float) -> int:
        """Devuelve el TTL restante en segundos (-2 si no existe o falla Redis)."""
        key = self._generate_key(prompt, model, temperature)
        try:
            return int(self.redis.ttl(key))
        except redis.RedisError as exc:
            logger.warning("No se pudo consultar el TTL en Redis: %s", exc)
            return -2

    def get_cached_response(
        self, prompt: str, model: str, temperature: float
    ) -> Optional[LLMResponse]:
        """Busca la clave en Redis; si existe y es válida, devuelve LLMResponse con cached=True."""
        key = self._generate_key(prompt, model, temperature)
        try:
            raw_data = self.redis.get(key)
        except redis.RedisError as exc:
            logger.warning("Error al leer desde Redis (fail-open): %s", exc)
            return None

        if raw_data is None:
            return None

        if isinstance(raw_data, bytes):
            raw_data = raw_data.decode("utf-8")

        try:
            data = json.loads(raw_data)
            data["cached"] = True
            return LLMResponse.model_validate(data)
        except (json.JSONDecodeError, TypeError, ValidationError) as exc:
            logger.warning("Entrada de caché corrupta para %s: %s", key, exc)
            return None

    def set_response(
        self,
        prompt: str,
        model: str,
        temperature: float,
        content: str,
        usage: LLMUsage | dict,
    ) -> LLMResponse:
        """Calcula el costo, valida el contrato LLMResponse y lo guarda en Redis con TTL."""
        validated_usage = usage if isinstance(usage, LLMUsage) else LLMUsage.model_validate(usage)
        cost = calculate_cost(
            model=model,
            input_tokens=validated_usage.prompt_tokens,
            output_tokens=validated_usage.completion_tokens,
        )

        response = LLMResponse(
            content=content,
            model=model,
            input_tokens=validated_usage.prompt_tokens,
            output_tokens=validated_usage.completion_tokens,
            cost=cost,
            cached=False,
        )

        key = self._generate_key(prompt, model, temperature)
        try:
            self.redis.setex(key, self.ttl, response.model_dump_json())
        except redis.RedisError as exc:
            logger.warning("Error al escribir en Redis (fail-open): %s", exc)

        return response
