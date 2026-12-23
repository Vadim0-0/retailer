from typing import Annotated

from fastapi import APIRouter, Query

from ...dependencies import DB, GameId, StoreId
from ...schemas.operation_history import (
  OperationFilters,
  OperationHistoryOut,
)
from ...services import store as store_service

router = APIRouter()


@router.get(
  "/{store_id}/operations",
  response_model=OperationHistoryOut,
  summary="Get store operations",
  description=(
    "Получение истории операций магазина "
    "с поиском, фильтрацией и курсорной пагинацией."
  ),
  responses={
    404: {
      "description": "Магазин не найден",
    },
    422: {
      "description": "Некорректные параметры фильтрации или курсор",
    },
  },
)
async def get_operations(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
  filters: Annotated[OperationFilters, Query()],
) -> OperationHistoryOut:
  return await store_service.get_operations(
    db,
    game_id,
    store_id,
    filters,
  )