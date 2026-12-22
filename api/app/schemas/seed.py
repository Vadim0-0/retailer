from decimal import Decimal
from typing import Annotated

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  TypeAdapter,
)

from ..enums import ProductCategory, StoreStage


class SeedProduct(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
    str_strip_whitespace=True,
  )

  sku: str = Field(
    min_length=7,
    max_length=7,
    pattern=r"^[A-Z]{3}-[0-9]{3}$",
  )

  name: str = Field(
    min_length=1,
    max_length=150,
  )

  category: ProductCategory

  base_purchase_price: int = Field(
    gt=0,
    strict=True,
  )

  base_sale_price: int = Field(
    gt=0,
    strict=True,
  )

  base_demand: Decimal = Field(
    gt=0,
    max_digits=8,
    decimal_places=4,
  )

  required_stage: StoreStage = StoreStage.KIOSK

  image_url: str | None = Field(
    default=None,
    max_length=500,
  )

  is_active: bool = True


SeedProductList = Annotated[
  list[SeedProduct],
  Field(min_length=1),
]


seed_product_adapter = TypeAdapter(
  SeedProductList,
)
