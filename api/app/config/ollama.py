from pydantic import Field

from .base import BaseConfig


class OllamaSettings(BaseConfig):
  ollama_enabled: bool = False

  ollama_base_url: str = "http://localhost:11434"

  ollama_model: str = "qwen3:1.7b"

  ollama_timeout: int = Field(
    default=30,
    ge=1,
    le=120,
  )

  ai_event_interval_days: int = Field(
    default=3,
    ge=1,
  )

  ai_event_max_duration: int = Field(
    default=3,
    ge=1,
    le=10,
  )
