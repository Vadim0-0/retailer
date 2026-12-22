from typing import TYPE_CHECKING

from sqlalchemy import (
  BigInteger,
  CheckConstraint,
  Integer,
  String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from .base import IdMixin, TimestampMixin

if TYPE_CHECKING:
  from .store import Store


class Game(IdMixin, TimestampMixin, Base):
  __tablename__ = "games"

  name: Mapped[str] = mapped_column(
    String(100),
  )

  seed: Mapped[int] = mapped_column(
    BigInteger,
    nullable=False,
  )

  current_day: Mapped[int] = mapped_column(
    Integer,
    default=1,
  )

  min_customers: Mapped[int] = mapped_column(Integer)
  max_customers: Mapped[int] = mapped_column(Integer)

  is_active: Mapped[bool] = mapped_column(
    default=True,
  )

  __table_args__ = (
    CheckConstraint("current_day >= 1"),
    CheckConstraint("min_customers >= 0"),
    CheckConstraint("max_customers >= min_customers"),
  )

  stores: Mapped[list[Store]] = relationship(
    back_populates="game",
    lazy="raise",
  )
