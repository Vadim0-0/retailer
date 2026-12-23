from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  computed_field,
  model_validator,
)

from ..enums import OperationSource, OperationType


class PurchaseItemCreate(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
  )

  product_id: int = Field(
    gt=0,
    le=2**63 - 1,
    strict=True,
    description="Идентификатор товара",
  )

  quantity: int = Field(
    gt=0,
    le=2**31 - 1,
    strict=True,
    description="Количество закупаемого товара",
  )


class PurchaseCreate(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
  )

  request_id: UUID

  items: list[PurchaseItemCreate] = Field(
    min_length=1,
    max_length=100,
    description="Список закупаемых товаров",
  )

  @model_validator(mode="after")
  def validate_unique_products(self) -> Self:
    product_ids = [item.product_id for item in self.items]

    if len(product_ids) != len(set(product_ids)):
      raise ValueError("Заказ содержит повторяющиеся товары")

    return self


class PurchaseItemOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  product_id: int

  quantity: int

  unit_price: int

  quantity_before: int

  quantity_after: int

  total_price: int


class PurchaseOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  id: int

  request_id: UUID

  store_id: int

  game_day: int

  type: OperationType

  source: OperationSource

  amount: int

  balance_before: int

  balance_after: int

  created_at: datetime

  items: list[PurchaseItemOut]

  @computed_field
  @property
  def total_quantity(self) -> int:
    return sum(item.quantity for item in self.items)

  @computed_field
  @property
  def total_cost(self) -> int:
    return sum(item.total_price for item in self.items)
