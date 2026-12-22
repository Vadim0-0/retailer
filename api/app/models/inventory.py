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

from .base import IdMixin, TimestampMixin

if TYPE_CHECKING:
  from .automation_rule import AutomationRule
  from .demand_profile import DemandProfile
  from .product import Product
  from .store import Store


class Inventory(IdMixin, TimestampMixin, Base):
  __tablename__ = "inventory"

  store_id: Mapped[int] = mapped_column(
    ForeignKey("stores.id"),
    index=True,
  )

  product_id: Mapped[int] = mapped_column(
    ForeignKey("products.id"),
    index=True,
  )

  quantity: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  purchase_price: Mapped[int] = mapped_column(
    BigInteger,
  )

  sale_price: Mapped[int] = mapped_column(
    BigInteger,
  )

  __table_args__ = (
    UniqueConstraint(
      "store_id",
      "product_id",
      name="uq_inventory_store_product",
    ),
    CheckConstraint("quantity >= 0"),
    CheckConstraint("purchase_price > 0"),
    CheckConstraint("sale_price > 0"),
  )

  store: Mapped[Store] = relationship(
    back_populates="inventory_items",
    lazy="raise",
  )

  product: Mapped[Product] = relationship(
    lazy="raise",
  )

  demand_profile: Mapped[DemandProfile | None] = relationship(
    back_populates="inventory",
    lazy="raise",
  )

  automation_rule: Mapped[AutomationRule | None] = relationship(
    back_populates="inventory",
    lazy="raise",
  )
