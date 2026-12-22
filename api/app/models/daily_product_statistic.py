from decimal import Decimal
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
  from .inventory import Inventory


class DailyProductStatistic(IdMixin, TimestampMixin, Base):
  __tablename__ = "daily_product_statistics"

  inventory_id: Mapped[int] = mapped_column(
    ForeignKey("inventory.id"),
  )

  game_day: Mapped[int] = mapped_column(
    Integer,
  )

  # Stock

  opening_quantity: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  closing_quantity: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  # Sales

  sold_quantity: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  sales_count: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  revenue: Mapped[int] = mapped_column(
    BigInteger,
    default=0,
  )

  # Purchases

  purchased_quantity: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  purchases_count: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  purchase_cost: Mapped[int] = mapped_column(
    BigInteger,
    default=0,
  )

  # Demand

  requested_quantity: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  lost_quantity: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  stockout_count: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  __table_args__ = (
    UniqueConstraint(
      "inventory_id",
      "game_day",
      name="uq_product_daily_statistics_inventory_day",
    ),
    CheckConstraint("game_day >= 1"),
    CheckConstraint("opening_quantity >= 0"),
    CheckConstraint("closing_quantity >= 0"),
    CheckConstraint("sold_quantity >= 0"),
    CheckConstraint("sales_count >= 0"),
    CheckConstraint("revenue >= 0"),
    CheckConstraint("purchased_quantity >= 0"),
    CheckConstraint("purchases_count >= 0"),
    CheckConstraint("purchase_cost >= 0"),
    CheckConstraint("requested_quantity >= 0"),
    CheckConstraint("lost_quantity >= 0"),
    CheckConstraint("stockout_count >= 0"),
    CheckConstraint(
      """
      closing_quantity =
        opening_quantity
        + purchased_quantity
        - sold_quantity
      """,
      name="ck_product_daily_statistics_stock_balance",
    ),
    CheckConstraint(
      "requested_quantity = sold_quantity + lost_quantity",
      name="ck_product_daily_statistics_demand_balance",
    ),
  )

  inventory: Mapped[Inventory] = relationship(
    lazy="raise",
  )

  @property
  def cash_result(self) -> int:
    return self.revenue - self.purchase_cost

  @property
  def average_sale_price(self) -> Decimal | None:
    if not self.sold_quantity:
      return None

    return Decimal(self.revenue) / self.sold_quantity

  @property
  def average_purchase_price(self) -> Decimal | None:
    if not self.purchased_quantity:
      return None

    return Decimal(self.purchase_cost) / self.purchased_quantity

  @property
  def fulfillment_rate(self) -> Decimal | None:
    if not self.requested_quantity:
      return None

    return Decimal(self.sold_quantity) / self.requested_quantity * 100
