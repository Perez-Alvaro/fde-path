"""Contratos de datos Pydantic v2 para partes de personal, chunks RAG y LLMs."""

from src.contracts.llm import LLMResponse, LLMUsage
from src.contracts.parte_personal import (
    ConvenioTipo,
    PartePersonalContrato,
    Quincena,
    RagChunkContrato,
    RegistroDiario,
)

__all__ = [
    "ConvenioTipo",
    "LLMResponse",
    "LLMUsage",
    "PartePersonalContrato",
    "Quincena",
    "RagChunkContrato",
    "RegistroDiario",
]
