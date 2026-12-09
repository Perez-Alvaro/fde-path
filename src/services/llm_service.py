"""Servicio de inferencia LLM respaldado por caché Redis."""

import time
from typing import Optional

from src.cache.redis_cache import CacheManager
from src.contracts.llm import LLMResponse, LLMUsage

_default_cache: Optional[CacheManager] = None


def get_default_cache() -> CacheManager:
    """Devuelve la instancia compartida de CacheManager (inicialización lazy)."""
    global _default_cache
    if _default_cache is None:
        _default_cache = CacheManager()
    return _default_cache


def get_completion(
    prompt: str,
    model: str = "gpt-4o",
    temp: float = 0.7,
    *,
    cache_manager: Optional[CacheManager] = None,
    simulated_latency_s: float = 0.25,
) -> LLMResponse:
    """Obtiene una respuesta desde caché (HIT) o simula la llamada al LLM y la guarda (MISS)."""
    cm = cache_manager or get_default_cache()

    cached_response = cm.get_cached_response(prompt, model, temp)
    if cached_response is not None:
        return cached_response

    if simulated_latency_s > 0:
        time.sleep(simulated_latency_s)

    simulated_content = f"Respuesta simulada de {model} para: '{prompt.strip()}'"
    usage = LLMUsage(
        prompt_tokens=max(1, len(prompt.split()) * 2),
        completion_tokens=45,
    )

    return cm.set_response(
        prompt=prompt,
        model=model,
        temperature=temp,
        content=simulated_content,
        usage=usage,
    )
