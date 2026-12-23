from typing import Literal

from pydantic import computed_field

from ..enums import OperationType
from .operation import ProductOperationCreate, ProductOperationOut


class PurchaseCreate(ProductOperationCreate):
  pass


class PurchaseOut(ProductOperationOut[Literal[OperationType.PURCHASE]]):
  @computed_field
  @property
  def total_cost(self) -> int:
    return self.items_total
