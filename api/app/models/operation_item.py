from typing import TYPE_CHECKING

from sqlalchemy import (
  BigInteger,
  CheckConstraint,
  ForeignKey,
  Integer,
  UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from .base import IdMixin

if TYPE_CHECKING:
  from .operation import Operation
  from .product import Product


class OperationItem(IdMixin, Base):
  __tablename__ = "operation_items"

  operation_id: Mapped[int] = mapped_column(
    ForeignKey("operations.id"),
  )

  product_id: Mapped[int] = mapped_column(
    ForeignKey("products.id"),
    index=True,
  )

  quantity: Mapped[int] = mapped_column(Integer)

  unit_price: Mapped[int] = mapped_column(BigInteger)

  quantity_before: Mapped[int] = mapped_column(Integer)

  quantity_after: Mapped[int] = mapped_column(Integer)

  __table_args__ = (
    UniqueConstraint("operation_id", "product_id"),
    CheckConstraint("quantity > 0"),
    CheckConstraint("unit_price > 0"),
    CheckConstraint("quantity_before >= 0"),
    CheckConstraint("quantity_after >= 0"),
    CheckConstraint(
      "abs(quantity_after - quantity_before) = quantity",
    ),
  )

  operation: Mapped[Operation] = relationship(
    back_populates="items",
    lazy="raise",
  )

  product: Mapped[Product] = relationship(
    lazy="raise",
  )

  @property
  def total_price(self) -> int:
    return self.quantity * self.unit_price

  @property
  def quantity_delta(self) -> int:
    return self.quantity_after - self.quantity_before
