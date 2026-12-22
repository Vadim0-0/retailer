from typing import TYPE_CHECKING, Any

from sqlalchemy import (
  CheckConstraint,
  ForeignKey,
  Index,
  Integer,
  String,
  Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from .base import IdMixin, TimestampMixin

if TYPE_CHECKING:
  from .game import Game


class GameEvent(IdMixin, TimestampMixin, Base):
  __tablename__ = "game_events"

  game_id: Mapped[int] = mapped_column(
    ForeignKey("games.id"),
    index=True,
  )

  title: Mapped[str] = mapped_column(String(150))

  description: Mapped[str] = mapped_column(Text)

  type: Mapped[str] = mapped_column(String(50))

  source: Mapped[str] = mapped_column(
    String(20),
    default="system",
  )

  start_day: Mapped[int] = mapped_column(Integer)

  end_day: Mapped[int] = mapped_column(Integer)

  effects: Mapped[dict[str, Any]] = mapped_column(
    JSONB,
    default=dict,
  )

  __table_args__ = (
    CheckConstraint("start_day >= 1"),
    CheckConstraint("end_day >= start_day"),
    CheckConstraint(
      "source IN ('system', 'ollama', 'fallback')",
    ),
    Index(
      "ix_game_events_game_period",
      "game_id",
      "start_day",
      "end_day",
    ),
  )

  game: Mapped[Game] = relationship(
    lazy="raise",
  )
