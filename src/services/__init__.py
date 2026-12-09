"""Servicios de aplicación e inferencia."""

from src.services.llm_service import get_completion, get_default_cache

__all__ = ["get_completion", "get_default_cache"]
