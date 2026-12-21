from urllib.parse import quote

from pydantic import Field, SecretStr

from .base import BaseConfig


class RedisSettings(BaseConfig):
  redis_host: str = "localhost"

  redis_port: int = Field(
    default=6379,
    ge=1,
    le=65535,
  )

  redis_password: SecretStr

  redis_db: int = Field(
    default=0,
    ge=0,
  )

  @property
  def redis_url(self) -> str:
    password = quote(
      self.redis_password.get_secret_value(),
      safe="",
    )

    return f"redis://:{password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
