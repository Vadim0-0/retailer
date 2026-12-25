from fastapi import APIRouter, status

from ...dependencies import DB, GameId, StoreId
from ...schemas.development import (
  DevelopmentCreate,
  DevelopmentInfo,
  DevelopmentOut,
)
from ...services import store as store_service

router = APIRouter()


@router.get(
  "/{store_id}/development",
  response_model=DevelopmentInfo,
  summary="Get development conditions",
  description=(
    "Получение условий улучшения торговой точки "
    "или открытия нового магазина. "
    "Возвращает стоимость, доступный прогресс, "
    "будущую вместимость склада и стоимость аренды."
  ),
  responses={
    404: {
      "description": "Игра или магазин не найдены",
    },
    409: {
      "description": "Игра или магазин неактивны",
    },
  },
)
async def get_development(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
) -> DevelopmentInfo:
  return await store_service.get_development(
    db,
    game_id,
    store_id,
  )


@router.post(
  "/{store_id}/development",
  response_model=DevelopmentOut,
  status_code=status.HTTP_200_OK,
  summary="Develop store",
  description=(
    "Улучшение ларька до магазина или открытие филиала. "
    "При улучшении сохраняются остатки, цены, история "
    "операций и задолженность. "
    "При открытии филиала создаётся новая торговая точка "
    "с собственным балансом и складом."
  ),
  responses={
    404: {
      "description": "Игра или магазин не найдены",
    },
    409: {
      "description": (
        "Не выполнены условия развития, "
        "недостаточно средств или запрос конфликтует "
        "с существующей операцией"
      ),
    },
    422: {
      "description": "Некорректные данные запроса",
    },
  },
)
async def develop_store(
  game_id: GameId,
  store_id: StoreId,
  data: DevelopmentCreate,
  db: DB,
) -> DevelopmentOut:
  async with db.begin():
    return await store_service.develop_store(
      db,
      game_id,
      store_id,
      data,
    )
