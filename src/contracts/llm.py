"""Contratos de datos Pydantic v2 para respuestas y uso de tokens de LLMs."""

from pydantic import BaseModel, Field


class LLMUsage(BaseModel):
    """Métricas de consumo de tokens reportadas por el proveedor LLM."""

    prompt_tokens: int = Field(..., ge=0, description="Tokens consumidos en el prompt de entrada")
    completion_tokens: int = Field(..., ge=0, description="Tokens generados en la respuesta")


class LLMResponse(BaseModel):
    """Esquema validado de respuesta LLM almacenada y recuperada desde Redis."""

    content: str = Field(..., min_length=1, description="Contenido devuelto por el LLM")
    model: str = Field(..., min_length=1, description="Modelo LLM utilizado")
    input_tokens: int = Field(..., ge=0, description="Tokens de entrada consumidos")
    output_tokens: int = Field(..., ge=0, description="Tokens de salida generados")
    cost: float = Field(..., ge=0.0, description="Costo estimado en USD")
    cached: bool = Field(default=False, description="Indica si la respuesta provino de Redis")
