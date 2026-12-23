from typing import Literal

from pydantic import computed_field

from ..enums import OperationType
from .operation import ProductOperationCreate, ProductOperationOut


class SaleCreate(ProductOperationCreate):
  pass


class SaleOut(ProductOperationOut[Literal[OperationType.SALE]]):
  @computed_field
  @property
  def total_revenue(self) -> int:
    return self.items_total
