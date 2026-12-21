from pydantic import Field, SecretStr
from sqlalchemy.engine import URL

from .base import BaseConfig


class DatabaseSettings(BaseConfig):
  postgres_db: str = "retailer"
  postgres_user: str = "retailer"

  postgres_password: SecretStr

  postgres_host: str = "localhost"

  postgres_port: int = Field(
    default=5432,
    ge=1,
    le=65535,
  )

  postgres_test_db: str = "retailer_test"

  @property
  def sqlalchemy_database_url(self) -> URL:
    return URL.create(
      drivername="postgresql+asyncpg",
      username=self.postgres_user,
      password=self.postgres_password.get_secret_value(),
      host=self.postgres_host,
      port=self.postgres_port,
      database=self.postgres_db,
    )

  @property
  def sqlalchemy_test_database_url(self) -> URL:
    return self.sqlalchemy_database_url.set(
      database=self.postgres_test_db,
    )
