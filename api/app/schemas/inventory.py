from decimal import Decimal

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  computed_field,
)

from .product import ProductShortOut


class InventoryProductOut(ProductShortOut):
  base_sale_price: int

  max_sale_price: int


class InventoryOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  id: int

  store_id: int

  product: InventoryProductOut

  quantity: int = Field(ge=0)

  purchase_price: int = Field(gt=0)

  sale_price: int = Field(gt=0)

  @computed_field
  @property
  def unit_margin(self) -> int:
    return self.sale_price - self.purchase_price

  @computed_field
  @property
  def markup_percent(self) -> Decimal:
    return (Decimal(self.unit_margin) / self.purchase_price * 100).quantize(Decimal("0.01"))

  @computed_field
  @property
  def price_deviation_percent(self) -> Decimal:
    return (
      Decimal(self.sale_price - self.product.base_sale_price) / self.product.base_sale_price * 100
    ).quantize(Decimal("0.01"))

  @computed_field
  @property
  def is_below_purchase_price(self) -> bool:
    return self.sale_price < self.purchase_price

  @computed_field
  @property
  def is_default_price(self) -> bool:
    return self.sale_price == self.product.base_sale_price
