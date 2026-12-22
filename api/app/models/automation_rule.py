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


class AutomationRule(IdMixin, TimestampMixin, Base):
  __tablename__ = "automation_rules"

  inventory_id: Mapped[int] = mapped_column(
    ForeignKey("inventory.id"),
  )

  min_quantity: Mapped[int] = mapped_column(
    Integer,
    default=5,
  )

  order_quantity: Mapped[int] = mapped_column(
    Integer,
    default=15,
  )

  minimum_balance: Mapped[int] = mapped_column(
    BigInteger,
    default=0,
  )

  is_enabled: Mapped[bool] = mapped_column(
    default=True,
  )

  last_triggered_day: Mapped[int | None] = mapped_column(
    Integer,
  )

  __table_args__ = (
    UniqueConstraint("inventory_id"),
    CheckConstraint("min_quantity >= 0"),
    CheckConstraint("order_quantity > 0"),
    CheckConstraint(
      "last_triggered_day IS NULL OR last_triggered_day >= 1",
    ),
    CheckConstraint(
      "minimum_balance >= 0",
      name="ck_automation_rules_minimum_balance",
    ),
  )

  inventory: Mapped[Inventory] = relationship(
    back_populates="automation_rule",
    lazy="raise",
  )
