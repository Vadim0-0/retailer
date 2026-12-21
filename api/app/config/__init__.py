from functools import lru_cache

from .database import DatabaseSettings
from .game import GameSettings
from .ollama import OllamaSettings
from .redis import RedisSettings


class Settings(
  DatabaseSettings,
  RedisSettings,
  OllamaSettings,
  GameSettings,
):
  pass


@lru_cache
def get_settings() -> Settings:
  return Settings.model_validate({})


settings = get_settings()
