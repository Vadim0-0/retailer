from fastapi import APIRouter

from ...dependencies import DB, GameId, StoreId
from ...schemas.store import StoreOut
from ...services import store as store_service

router = APIRouter()


@router.get(
  "/{store_id}",
  response_model=StoreOut,
  summary="Get store",
  description="Получение полного состояния торговой точки.",
  responses={
    404: {
      "description": "Магазин не найден",
    },
  },
)
async def get_store(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
) -> StoreOut:
  return await store_service.get_store(
    db,
    game_id,
    store_id,
  )
