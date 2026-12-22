from pydantic import BaseModel, ConfigDict, Field

from .product import ProductShortOut


class InventoryOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  id: int

  store_id: int

  product: ProductShortOut

  quantity: int = Field(ge=0)

  purchase_price: int = Field(gt=0)

  sale_price: int = Field(gt=0)
