import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
  BigInteger,
  CheckConstraint,
  ForeignKey,
  Index,
  Integer,
  String,
  Text,
  UniqueConstraint,
  text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from .base import CreatedAtMixin, IdMixin

if TYPE_CHECKING:
  from .operation_item import OperationItem
  from .store import Store


class Operation(IdMixin, CreatedAtMixin, Base):
  __tablename__ = "operations"

  store_id: Mapped[int] = mapped_column(
    ForeignKey("stores.id"),
  )

  request_id: Mapped[uuid.UUID] = mapped_column(
    default=uuid.uuid7,
  )

  game_day: Mapped[int] = mapped_column(Integer)

  type: Mapped[str] = mapped_column(String(30))

  source: Mapped[str] = mapped_column(
    String(30),
    default="player",
  )

  amount: Mapped[int] = mapped_column(BigInteger)

  balance_before: Mapped[int] = mapped_column(
    BigInteger,
  )

  balance_after: Mapped[int] = mapped_column(
    BigInteger,
  )

  description: Mapped[str | None] = mapped_column(
    Text,
  )

  rent_penalty_paid: Mapped[int | None] = mapped_column(
    BigInteger,
  )

  __table_args__ = (
    UniqueConstraint(
      "store_id",
      "request_id",
      name="uq_operations_store_request",
    ),
    CheckConstraint("game_day >= 1"),
    CheckConstraint("balance_before >= 0"),
    CheckConstraint("balance_after >= 0"),
    CheckConstraint(
      "balance_after = balance_before + amount",
    ),
    CheckConstraint(
      """
      type IN (
        'initial_balance',
        'purchase',
        'sale',
        'withdrawal',
        'upgrade',
        'rent',
        'delivery'
      )
      """,
    ),
    CheckConstraint(
      """
      (type = 'initial_balance' AND amount >= 0)
      OR (type = 'sale' AND amount > 0)
      OR (
        type IN (
          'purchase', 'withdrawal', 'upgrade',
          'rent', 'delivery'
        )
        AND amount < 0
      )
      """,
    ),
    CheckConstraint(
      """
      source IN (
        'player',
        'automation',
        'simulation',
        'system'
      )
      """,
    ),
    CheckConstraint(
      """
      type != 'initial_balance'
      OR balance_before = 0
      """,
      name="ck_operations_initial_balance_before",
    ),
    CheckConstraint(
      """
      rent_penalty_paid IS NULL
      OR (
        type = 'rent'
        AND rent_penalty_paid BETWEEN 0 AND -amount
      )
      """,
      name="ck_operation_rent_penalty_paid",
    ),
    Index(
      "ix_operations_store_day",
      "store_id",
      "game_day",
      "id",
    ),
    Index(
      "ix_operations_store_type",
      "store_id",
      "type",
      "id",
    ),
    Index(
      "uq_operations_initial_balance_per_store",
      "store_id",
      unique=True,
      postgresql_where=text("type = 'initial_balance'"),
    ),
  )

  store: Mapped[Store] = relationship(
    lazy="raise",
  )

  items: Mapped[list[OperationItem]] = relationship(
    back_populates="operation",
    lazy="raise",
    order_by="OperationItem.id",
  )

  @property
  def items_total(self) -> int:
    return sum(item.total_price for item in self.items)
