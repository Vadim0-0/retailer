from pydantic import computed_field

from .operation import ProductOperationCreate, ProductOperationOut


class SaleCreate(ProductOperationCreate):
  pass


class SaleOut(ProductOperationOut):
  @computed_field
  @property
  def total_revenue(self) -> int:
    return self.items_total
