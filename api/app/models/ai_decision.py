from typing import TYPE_CHECKING, Any

from sqlalchemy import (
  CheckConstraint,
  ForeignKey,
  Integer,
  String,
  Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from .base import CreatedAtMixin, IdMixin

if TYPE_CHECKING:
  from .game import Game
  from .game_event import GameEvent


class AiDecision(IdMixin, CreatedAtMixin, Base):
  __tablename__ = "ai_decisions"

  game_id: Mapped[int] = mapped_column(
    ForeignKey("games.id"),
    index=True,
  )

  event_id: Mapped[int | None] = mapped_column(
    ForeignKey("game_events.id"),
  )

  game_day: Mapped[int] = mapped_column(Integer)

  model: Mapped[str] = mapped_column(String(100))

  input_data: Mapped[dict[str, Any]] = mapped_column(
    JSONB,
    default=dict,
  )

  output_data: Mapped[dict[str, Any] | None] = mapped_column(
    JSONB,
  )

  status: Mapped[str] = mapped_column(String(30))

  error_message: Mapped[str | None] = mapped_column(
    Text,
  )

  duration_ms: Mapped[int | None] = mapped_column(
    Integer,
  )

  prompt_version: Mapped[str] = mapped_column(
    String(30),
    default="1.0",
  )

  __table_args__ = (
    CheckConstraint("game_day >= 1"),
    CheckConstraint(
      "duration_ms IS NULL OR duration_ms >= 0",
    ),
    CheckConstraint(
      """
      status IN (
        'pending',
        'success',
        'failed',
        'rejected',
        'fallback'
      )
      """,
    ),
  )

  game: Mapped[Game] = relationship(
    lazy="raise",
  )

  event: Mapped[GameEvent | None] = relationship(
    lazy="raise",
  )
