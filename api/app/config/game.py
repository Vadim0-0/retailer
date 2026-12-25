from pydantic import Field, model_validator

from .base import BaseConfig


class GameSettings(BaseConfig):
  game_starting_balance: int = Field(
    default=1_500_000,
    ge=0,
  )

  game_initial_reputation: int = Field(
    default=50,
    ge=0,
    le=100,
  )

  game_initial_capacity: int = Field(
    default=150,
    gt=0,
  )

  game_min_customers: int = Field(
    default=15,
    ge=0,
  )

  game_max_customers: int = Field(
    default=25,
    ge=0,
  )

  game_minimum_withdrawal_reserve: int = Field(
    default=100_000,
    ge=0,
    description="Минимальный остаток при выводе денег в копейках",
  )

  game_kiosk_daily_rent: int = Field(
    default=20_000,
    ge=0,
    le=10**9,
    description="Ежедневная аренда ларька в копейках",
  )

  game_store_daily_rent: int = Field(
    default=75_000,
    ge=0,
    le=10**9,
    description="Ежедневная аренда магазина в копейках",
  )

  game_kiosk_rent_penalty_bps: int = Field(
    default=500,
    ge=0,
    le=10_000,
    description="Ежедневная пеня за аренду в базисных пунктах",
  )

  @model_validator(mode="after")
  def validate_customer_range(self):
    if self.game_min_customers > self.game_max_customers:
      raise ValueError("Минимальное количество покупателей больше максимального")

    return self
