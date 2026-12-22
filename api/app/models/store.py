from typing import TYPE_CHECKING

from sqlalchemy import (
  BigInteger,
  CheckConstraint,
  ForeignKey,
  Integer,
  SmallInteger,
  String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from .base import IdMixin, TimestampMixin

if TYPE_CHECKING:
  from .game import Game
  from .inventory import Inventory


class Store(IdMixin, TimestampMixin, Base):
  __tablename__ = "stores"

  game_id: Mapped[int] = mapped_column(
    ForeignKey("games.id"),
    index=True,
  )

  name: Mapped[str] = mapped_column(String(100))

  stage: Mapped[str] = mapped_column(
    String(20),
    default="kiosk",
  )

  balance: Mapped[int] = mapped_column(BigInteger)

  reputation: Mapped[int] = mapped_column(SmallInteger)

  capacity: Mapped[int] = mapped_column(Integer)

  daily_rent: Mapped[int] = mapped_column(
    BigInteger,
    default=0,
  )

  opened_day: Mapped[int] = mapped_column(
    Integer,
    default=1,
  )

  is_active: Mapped[bool] = mapped_column(
    default=True,
  )

  __table_args__ = (
    CheckConstraint("balance >= 0"),
    CheckConstraint("capacity > 0"),
    CheckConstraint("daily_rent >= 0"),
    CheckConstraint("reputation BETWEEN 0 AND 100"),
    CheckConstraint("opened_day >= 1"),
    CheckConstraint("stage IN ('kiosk', 'store')"),
  )

  game: Mapped[Game] = relationship(
    back_populates="stores",
    lazy="raise",
  )

  inventory_items: Mapped[list[Inventory]] = relationship(
    back_populates="store",
    lazy="raise",
  )
