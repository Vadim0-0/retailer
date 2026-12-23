from typing import Annotated, Self

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  model_validator,
)

from .inventory import InventoryOut

Price = Annotated[
  int,
  Field(
    gt=0,
    le=2**63 - 1,
    strict=True,
  ),
]


class PriceItemUpdate(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
  )

  product_id: int = Field(
    gt=0,
    le=2**63 - 1,
    strict=True,
    description="Идентификатор товара",
  )

  expected_sale_price: Price = Field(
    description="Цена товара на момент открытия редактирования",
  )

  sale_price: Price | None = Field(
    description=("Новая цена продажи в копейках. Передача null возвращает базовую цену товара"),
  )


class PricesUpdate(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
  )

  items: list[PriceItemUpdate] = Field(
    min_length=1,
    max_length=100,
    description="Список изменяемых цен",
  )

  @model_validator(mode="after")
  def validate_unique_products(self) -> Self:
    product_ids = [item.product_id for item in self.items]

    if len(product_ids) != len(set(product_ids)):
      raise ValueError("Список содержит повторяющиеся товары")

    return self


class PricesOut(BaseModel):
  store_id: int

  changed_count: int = Field(
    ge=0,
    description="Количество фактически изменённых цен",
  )

  items: list[InventoryOut]
