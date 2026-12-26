from typing import TYPE_CHECKING, Any

from sqlalchemy import (
  CheckConstraint,
  ForeignKey,
  Integer,
  String,
  Text,
  UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from .base import CreatedAtMixin, IdMixin

if TYPE_CHECKING:
  from .automation_rule import AutomationRule
  from .operation import Operation


class AutomationLog(IdMixin, CreatedAtMixin, Base):
  __tablename__ = "automation_logs"

  rule_id: Mapped[int] = mapped_column(
    ForeignKey("automation_rules.id"),
    index=True,
  )

  operation_id: Mapped[int | None] = mapped_column(
    ForeignKey("operations.id"),
  )

  game_day: Mapped[int] = mapped_column(Integer)

  status: Mapped[str] = mapped_column(String(30))

  message: Mapped[str] = mapped_column(Text)

  snapshot: Mapped[dict[str, Any]] = mapped_column(
    JSONB,
    default=dict,
  )

  __table_args__ = (
    CheckConstraint("game_day >= 1"),
    CheckConstraint(
      "status IN ('success', 'skipped', 'failed')",
    ),
    CheckConstraint(
      """
      (status = 'success' AND operation_id IS NOT NULL)
      OR
      (status IN ('skipped', 'failed') AND operation_id IS NULL)
      """,
    ),
    UniqueConstraint(
      "rule_id",
      "game_day",
      name="uq_automation_logs_rule_day",
    ),
  )

  rule: Mapped[AutomationRule] = relationship(
    lazy="raise",
  )

  operation: Mapped[Operation | None] = relationship(
    lazy="raise",
  )
