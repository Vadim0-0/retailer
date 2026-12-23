from fastapi import APIRouter

from ...dependencies import DB, GameId, StoreId
from ...schemas.customer import CustomersPreviewOut
from ...services import simulation as simulation_service

router = APIRouter()


@router.get(
  "/{store_id}/customers/preview",
  response_model=CustomersPreviewOut,
  summary="Preview customers",
  description=(
    "Предварительная генерация покупателей и их корзин "
    "для текущего игрового дня. "
    "Учитываются цены, бюджет, спрос и доступные остатки. "
    "Деньги и остатки магазина не изменяются."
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
async def preview_customers(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
) -> CustomersPreviewOut:
  return await simulation_service.preview_customers(
    db,
    game_id,
    store_id,
  )
