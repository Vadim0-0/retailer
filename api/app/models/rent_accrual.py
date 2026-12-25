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

from .base import CreatedAtMixin, IdMixin

if TYPE_CHECKING:
  from .store import Store


class RentAccrual(IdMixin, CreatedAtMixin, Base):
  __tablename__ = "rent_accruals"

  store_id: Mapped[int] = mapped_column(
    ForeignKey("stores.id"),
  )

  game_day: Mapped[int] = mapped_column(
    Integer,
  )

  rent_amount: Mapped[int] = mapped_column(
    BigInteger,
  )

  principal_before: Mapped[int] = mapped_column(
    BigInteger,
  )

  penalty_before: Mapped[int] = mapped_column(
    BigInteger,
  )

  rate_bps: Mapped[int] = mapped_column(
    Integer,
  )

  penalty_amount: Mapped[int] = mapped_column(
    BigInteger,
  )

  __table_args__ = (
    UniqueConstraint(
      "store_id",
      "game_day",
      name="uq_rent_store_day",
    ),

    CheckConstraint("game_day >= 1"),

    CheckConstraint("rent_amount >= 0"),

    CheckConstraint("principal_before >= 0"),

    CheckConstraint("penalty_before >= 0"),

    CheckConstraint("penalty_amount >= 0"),

    CheckConstraint("rate_bps BETWEEN 0 AND 10000"),
  )

  store: Mapped[Store] = relationship(
    lazy="raise",
  )

  @property
  def debt_before(self) -> int:
    return self.principal_before + self.penalty_before

  @property
  def total_accrued(self) -> int:
    return self.rent_amount + self.penalty_amount

  @property
  def debt_after(self) -> int:
    return self.debt_before + self.total_accrued