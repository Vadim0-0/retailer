from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
  CheckConstraint,
  ForeignKey,
  Integer,
  Numeric,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from .base import IdMixin, TimestampMixin

if TYPE_CHECKING:
  from .inventory import Inventory


class DemandProfile(IdMixin, TimestampMixin, Base):
  __tablename__ = "demand_profiles"

  inventory_id: Mapped[int] = mapped_column(
    ForeignKey("inventory.id"),
    unique=True,
  )

  multiplier: Mapped[Decimal] = mapped_column(
    Numeric(8, 4),
    default=Decimal("1.0"),
  )

  learning_rate: Mapped[Decimal] = mapped_column(
    Numeric(8, 4),
    default=Decimal("0.1"),
  )

  history_days: Mapped[int] = mapped_column(
    Integer,
    default=7,
  )

  last_updated_day: Mapped[int | None] = mapped_column(
    Integer,
  )

  reset_day: Mapped[int | None] = mapped_column(
    Integer,
  )

  is_enabled: Mapped[bool] = mapped_column(
    default=True,
  )

  __table_args__ = (
    CheckConstraint("multiplier BETWEEN 0.5 AND 2.0"),
    CheckConstraint("learning_rate BETWEEN 0 AND 1"),
    CheckConstraint("history_days > 0"),
  )

  inventory: Mapped[Inventory] = relationship(
    back_populates="demand_profile",
    lazy="raise",
  )
