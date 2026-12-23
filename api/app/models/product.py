from decimal import Decimal

from sqlalchemy import (
  BigInteger,
  CheckConstraint,
  Numeric,
  String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

from .base import IdMixin, TimestampMixin


class Product(IdMixin, TimestampMixin, Base):
  __tablename__ = "products"

  sku: Mapped[str] = mapped_column(
    String(50),
    unique=True,
  )

  name: Mapped[str] = mapped_column(
    String(150),
    index=True,
  )

  category: Mapped[str] = mapped_column(
    String(50),
    index=True,
  )

  base_purchase_price: Mapped[int] = mapped_column(
    BigInteger,
  )

  base_sale_price: Mapped[int] = mapped_column(
    BigInteger,
  )

  base_demand: Mapped[Decimal] = mapped_column(
    Numeric(8, 4),
    default=Decimal("1.0"),
  )

  required_stage: Mapped[str] = mapped_column(
    String(20),
    default="kiosk",
  )

  image_url: Mapped[str | None] = mapped_column(
    String(500),
  )

  is_active: Mapped[bool] = mapped_column(
    default=True,
  )

  __table_args__ = (
    CheckConstraint("base_purchase_price > 0"),
    CheckConstraint("base_sale_price > 0"),
    CheckConstraint("base_demand >= 0"),
    CheckConstraint(
      "required_stage IN ('kiosk', 'store')",
    ),
  )

  @property
  def max_sale_price(self) -> int:
    return min(
      self.base_sale_price * 3,
      2**63 - 1,
    )
