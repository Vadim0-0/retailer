from typing import Annotated

from fastapi import Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from .database import get_db

DB = Annotated[
  AsyncSession,
  Depends(get_db),
]


GameId = Annotated[
  int,
  Path(
    gt=0,
    le=2**63 - 1,
    description="Идентификатор игровой сессии",
  ),
]


StoreId = Annotated[
  int,
  Path(
    gt=0,
    le=2**63 - 1,
    description="Идентификатор торговой точки",
  ),
]
