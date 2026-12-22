from decimal import Decimal

from pydantic import BaseModel, ConfigDict, computed_field

from ..enums import ProductCategory, StoreStage


class ProductShortOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  id: int

  sku: str

  name: str

  category: ProductCategory

  image_url: str | None


class ProductOut(ProductShortOut):
  base_purchase_price: int

  base_sale_price: int

  base_demand: Decimal

  required_stage: StoreStage

  is_active: bool

  @computed_field
  @property
  def base_unit_profit(self) -> int:
    return self.base_sale_price - self.base_purchase_price

  @computed_field
  @property
  def base_markup_percent(self) -> Decimal:
    return (
      Decimal(self.base_sale_price - self.base_purchase_price) / self.base_purchase_price * 100
    ).quantize(Decimal("0.01"))
