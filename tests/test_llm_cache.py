"""Tests unitarios para contratos LLM, caché Redis, latencia, TTL y fail-open."""

import time

import fakeredis
import pytest
import redis
from pydantic import ValidationError

from src.cache.redis_cache import CacheManager, calculate_cost
from src.contracts.llm import LLMResponse, LLMUsage


@pytest.fixture
def cache_manager() -> CacheManager:
    client = fakeredis.FakeRedis(decode_responses=True)
    return CacheManager(ttl=3600, redis_client=client)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"content": "", "model": "gpt-4o", "input_tokens": 10, "output_tokens": 10, "cost": 0.01},
        {"content": "ok", "model": "", "input_tokens": 10, "output_tokens": 10, "cost": 0.01},
        {"content": "ok", "model": "gpt-4o", "input_tokens": -1, "output_tokens": 10, "cost": 0.01},
        {"content": "ok", "model": "gpt-4o", "input_tokens": 10, "output_tokens": -1, "cost": 0.01},
        {"content": "ok", "model": "gpt-4o", "input_tokens": 10, "output_tokens": 10, "cost": -0.1},
    ],
)
def test_llm_response_rechaza_valores_invalidos(kwargs: dict) -> None:
    with pytest.raises(ValidationError):
        LLMResponse(**kwargs)


@pytest.mark.parametrize(
    ("prompt_tokens", "completion_tokens"),
    [
        (-1, 10),
        (10, -1),
    ],
)
def test_llm_usage_rechaza_tokens_negativos(prompt_tokens: int, completion_tokens: int) -> None:
    with pytest.raises(ValidationError):
        LLMUsage(prompt_tokens=prompt_tokens, completion_tokens=completion_tokens)


@pytest.mark.parametrize("ttl_invalido", [0, -1, -300])
def test_cache_manager_rechaza_ttl_no_positivo(ttl_invalido: int) -> None:
    client = fakeredis.FakeRedis(decode_responses=True)
    with pytest.raises(ValueError, match="TTL"):
        CacheManager(ttl=ttl_invalido, redis_client=client)


def test_generacion_clave_normaliza_y_diferencia_parametros(cache_manager: CacheManager) -> None:
    k_base = cache_manager._generate_key("¿Qué es Redis?", "gpt-4o", 0.7)
    k_normalizada = cache_manager._generate_key("   ¿qué   es REDIS?  ", "gpt-4o", 0.7)
    k_otro_modelo = cache_manager._generate_key("¿Qué es Redis?", "gpt-3.5-turbo", 0.7)
    k_otra_temp = cache_manager._generate_key("¿Qué es Redis?", "gpt-4o", 0.2)

    cm_v2 = CacheManager(
        ttl=3600,
        schema_version="v2",
        redis_client=cache_manager.redis,
    )
    k_otra_version = cm_v2._generate_key("¿Qué es Redis?", "gpt-4o", 0.7)

    assert k_base.startswith("llm_cache:")
    assert k_base == k_normalizada
    assert len({k_base, k_otro_modelo, k_otra_temp, k_otra_version}) == 4


def test_calculo_de_costos_por_modelo() -> None:
    cost_4o = calculate_cost("gpt-4o", input_tokens=1_000_000, output_tokens=1_000_000)
    cost_35 = calculate_cost("gpt-3.5-turbo", input_tokens=1_000_000, output_tokens=1_000_000)
    cost_unknown = calculate_cost("modelo-inexistente", input_tokens=1_000, output_tokens=500)

    assert cost_4o == pytest.approx(20.0)
    assert cost_35 == pytest.approx(2.0)
    assert cost_unknown == 0.0


def test_flujo_miss_hit_y_reduccion_de_latencia(cache_manager: CacheManager) -> None:
    prompt = "¿Qué es Redis?"
    usage = LLMUsage(prompt_tokens=20, completion_tokens=45)

    # MISS inicial
    assert cache_manager.get_cached_response(prompt, "gpt-4o", 0.7) is None
    r1 = cache_manager.set_response(
        prompt=prompt,
        model="gpt-4o",
        temperature=0.7,
        content="Almacén en memoria clave-valor.",
        usage=usage,
    )
    assert r1.cached is False

    # HIT con normalización de espacios y mayúsculas
    r2 = cache_manager.get_cached_response("   ¿qué   es REDIS?  ", "gpt-4o", 0.7)
    assert r2 is not None
    assert r2.cached is True
    assert r2.content == r1.content
    assert r2.cost == pytest.approx(r1.cost)

    # Otro modelo debe producir MISS y menor costo
    assert cache_manager.get_cached_response(prompt, "gpt-3.5-turbo", 0.7) is None
    r3 = cache_manager.set_response(
        prompt=prompt,
        model="gpt-3.5-turbo",
        temperature=0.7,
        content="Almacén en memoria clave-valor.",
        usage=usage,
    )
    assert r3.cached is False
    assert r3.cost < r1.cost


def test_ttl_configurado_y_expiracion_controlada() -> None:
    client = fakeredis.FakeRedis(decode_responses=True)
    usage = LLMUsage(prompt_tokens=10, completion_tokens=20)

    # Validar TTL positivo sin truncamiento de subsegundo
    cache_2s = CacheManager(ttl=2, redis_client=client)
    prompt_2s = "Prueba de TTL positivo"
    r_2s = cache_2s.set_response(prompt_2s, "gpt-4o", 0.0, "ok", usage)
    assert r_2s.cached is False
    ttl_restante = cache_2s.get_ttl(prompt_2s, "gpt-4o", 0.0)
    assert 0 < ttl_restante <= 2

    # Validar expiración real con TTL=1s
    short_cache = CacheManager(ttl=1, redis_client=client)
    prompt = "Prueba de expiración controlada"
    r1 = short_cache.set_response(prompt, "gpt-4o", 0.0, "ok", usage)
    assert r1.cached is False
    r2 = short_cache.get_cached_response(prompt, "gpt-4o", 0.0)
    assert r2 is not None and r2.cached is True

    time.sleep(1.15)

    assert short_cache.get_cached_response(prompt, "gpt-4o", 0.0) is None
    assert short_cache.get_ttl(prompt, "gpt-4o", 0.0) == -2


def test_fail_open_cuando_redis_falla() -> None:
    class _BrokenRedis:
        def ping(self) -> bool:
            raise redis.ConnectionError("Redis caído")

        def get(self, key: str):
            raise redis.ConnectionError("Redis caído")

        def setex(self, key: str, ttl: int, value: str):
            raise redis.ConnectionError("Redis caído")

        def ttl(self, key: str) -> int:
            raise redis.ConnectionError("Redis caído")

    broken_cache = CacheManager(ttl=60, redis_client=_BrokenRedis())  # type: ignore[arg-type]

    assert broken_cache.healthcheck() is False
    assert broken_cache.get_ttl("hola", "gpt-4o", 0.7) == -2
    assert broken_cache.get_cached_response("Prueba fail-open", "gpt-4o", 0.7) is None

    res = broken_cache.set_response(
        prompt="Prueba fail-open",
        model="gpt-4o",
        temperature=0.7,
        content="Respuesta sin caché",
        usage=LLMUsage(prompt_tokens=10, completion_tokens=20),
    )
    assert isinstance(res, LLMResponse)
    assert res.cached is False
    assert res.model == "gpt-4o"
