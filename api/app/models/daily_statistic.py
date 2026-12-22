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
  from .store import Store


class DailyStatistic(IdMixin, TimestampMixin, Base):
  __tablename__ = "daily_statistics"

  store_id: Mapped[int] = mapped_column(
    ForeignKey("stores.id"),
  )

  game_day: Mapped[int] = mapped_column(Integer)

  revenue: Mapped[int] = mapped_column(
    BigInteger,
    default=0,
  )

  expenses: Mapped[int] = mapped_column(
    BigInteger,
    default=0,
  )

  withdrawals: Mapped[int] = mapped_column(
    BigInteger,
    default=0,
  )

  customers_count: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  sales_count: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  sold_items: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  missed_customers: Mapped[int] = mapped_column(
    Integer,
    default=0,
  )

  __table_args__ = (
    UniqueConstraint("store_id", "game_day"),
    CheckConstraint("game_day >= 1"),
    CheckConstraint("revenue >= 0"),
    CheckConstraint("expenses >= 0"),
    CheckConstraint("withdrawals >= 0"),
    CheckConstraint("customers_count >= 0"),
    CheckConstraint("sales_count >= 0"),
    CheckConstraint("sold_items >= 0"),
    CheckConstraint("missed_customers >= 0"),
    CheckConstraint(
      "missed_customers <= customers_count",
    ),
  )

  store: Mapped[Store] = relationship(
    lazy="raise",
  )

  @property
  def cash_result(self) -> int:
    return self.revenue - self.expenses
