from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
  CheckConstraint,
  ForeignKey,
  Index,
  Integer,
  Numeric,
  String,
  Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from .base import CreatedAtMixin, IdMixin

if TYPE_CHECKING:
  from .demand_profile import DemandProfile


class DemandHistory(IdMixin, CreatedAtMixin, Base):
  __tablename__ = "demand_history"

  demand_profile_id: Mapped[int] = mapped_column(
    ForeignKey("demand_profiles.id"),
  )

  game_day: Mapped[int] = mapped_column(
    Integer,
  )

  change_type: Mapped[str] = mapped_column(
    String(20),
    default="adaptation",
  )

  previous_multiplier: Mapped[Decimal] = mapped_column(
    Numeric(8, 4),
  )

  new_multiplier: Mapped[Decimal] = mapped_column(
    Numeric(8, 4),
  )

  signals: Mapped[dict[str, Any]] = mapped_column(
    JSONB,
    default=dict,
  )

  reason: Mapped[str] = mapped_column(
    Text,
  )

  __table_args__ = (
    CheckConstraint("game_day >= 1"),
    CheckConstraint(
      "change_type IN ('adaptation', 'reset')",
    ),
    CheckConstraint(
      "previous_multiplier BETWEEN 0.5 AND 2.0",
    ),
    CheckConstraint(
      "new_multiplier BETWEEN 0.5 AND 2.0",
    ),
    Index(
      "ix_demand_history_profile_day",
      "demand_profile_id",
      "game_day",
      "id",
    ),
  )

  profile: Mapped[DemandProfile] = relationship(
    lazy="raise",
  )
