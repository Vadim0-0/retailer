from fastapi import APIRouter, status

from ...dependencies import DB, GameId, StoreId
from ...schemas.purchase import PurchaseCreate, PurchaseOut
from ...schemas.sale import SaleCreate, SaleOut
from ...services import store as store_service

router = APIRouter()


@router.post(
  "/{store_id}/purchase",
  response_model=PurchaseOut,
  status_code=status.HTTP_200_OK,
  summary="Purchase products",
  description="Закупка и поступление товаров на склад магазина.",
  responses={
    404: {
      "description": "Игра или магазин не найдены",
    },
    409: {
      "description": (
        "Недостаточно денег или места на складе, "
        "товар недоступен либо операция запрещена"
      ),
    },
  },
)
async def purchase_products(
  game_id: GameId,
  store_id: StoreId,
  data: PurchaseCreate,
  db: DB,
) -> PurchaseOut:
  async with db.begin():
    return await store_service.purchase_products(
      db,
      game_id,
      store_id,
      data,
    )


@router.post(
  "/{store_id}/sale",
  response_model=SaleOut,
  status_code=status.HTTP_200_OK,
  summary="Sell products",
  description="Продажа товаров и списание остатков со склада магазина.",
  responses={
    404: {
      "description": "Игра или магазин не найдены",
    },
    409: {
      "description": (
        "Недостаточно товара на складе, "
        "товар недоступен либо операция запрещена"
      ),
    },
  },
)
async def sell_products(
  game_id: GameId,
  store_id: StoreId,
  data: SaleCreate,
  db: DB,
) -> SaleOut:
  async with db.begin():
    return await store_service.sell_products(
      db,
      game_id,
      store_id,
      data,
    )