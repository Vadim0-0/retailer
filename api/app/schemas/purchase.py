from pydantic import computed_field

from .operation import ProductOperationCreate, ProductOperationOut


class PurchaseCreate(ProductOperationCreate):
  pass


class PurchaseOut(ProductOperationOut):
  @computed_field
  @property
  def total_cost(self) -> int:
    return self.items_total
