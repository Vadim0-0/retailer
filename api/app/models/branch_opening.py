from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class BranchOpening(Base):
  __tablename__ = "branch_openings"

  operation_id: Mapped[int] = mapped_column(
    ForeignKey("operations.id"),
    primary_key=True,
    autoincrement=False,
  )

  initial_operation_id: Mapped[int] = mapped_column(
    ForeignKey("operations.id"),
    unique=True,
  )

  branch_name: Mapped[str] = mapped_column(
    String(100),
  )
