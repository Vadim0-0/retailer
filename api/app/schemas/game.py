from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from ..enums import StoreStage
from .store import StoreShortOut


class GameCreate(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
    str_strip_whitespace=True,
  )

  game_name: str = Field(
    min_length=1,
    max_length=100,
  )

  store_name: str = Field(
    min_length=1,
    max_length=100,
  )


class GameShortOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  id: int

  name: str

  current_day: int

  is_active: bool

  created_at: datetime

  updated_at: datetime


class GameOut(GameShortOut):
  min_customers: int

  max_customers: int

  stores: list[StoreShortOut]

  @computed_field
  @property
  def stores_count(self) -> int:
    return len(self.stores)

  @computed_field
  @property
  def active_stores_count(self) -> int:
    return sum(1 for store in self.stores if store.is_active)

  @computed_field
  @property
  def available_balance(self) -> int:
    return sum(store.balance for store in self.stores if store.is_active)

  @computed_field
  @property
  def total_daily_rent(self) -> int:
    return sum(store.daily_rent for store in self.stores if store.is_active)

  @computed_field
  @property
  def total_capacity(self) -> int:
    return sum(store.capacity for store in self.stores if store.is_active)

  @computed_field
  @property
  def is_network(self) -> bool:
    return self.active_stores_count >= 2

  @computed_field
  @property
  def business_stage(
    self,
  ) -> Literal["kiosk", "store", "network", "inactive"]:
    active_stores = [store for store in self.stores if store.is_active]

    if not active_stores:
      return "inactive"

    if len(active_stores) >= 2:
      return "network"

    if active_stores[0].stage == StoreStage.STORE:
      return "store"

    return "kiosk"
