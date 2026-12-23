from typing import Annotated

from fastapi import APIRouter, Query, status

from ..dependencies import DB, GameId, StoreId
from ..enums import ProductCategory

from ..schemas.inventory import InventoryOut
from ..schemas.purchase import PurchaseCreate, PurchaseOut
from ..schemas.sale import SaleCreate, SaleOut
from ..schemas.store import StoreOut
from ..schemas.withdrawal import (
  WithdrawalCreate,
  WithdrawalInfoOut,
  WithdrawalOut,
)

from ..services import store as store_service

router = APIRouter(
  prefix="/game/{game_id}/store",
  tags=["Store"],
)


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


@router.get(
  "/{store_id}/inventory",
  response_model=list[InventoryOut],
  summary="Get store inventory",
  description="Получение товаров на складе с поиском и фильтрацией.",
  responses={
    404: {
      "description": "Магазин не найден",
    },
  },
)
async def get_inventory(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
  search: Annotated[
    str | None,
    Query(
      max_length=150,
      pattern=r"^[^\x00]*$",
      description="Поиск по названию или SKU",
    ),
  ] = None,
  category: Annotated[
    ProductCategory | None,
    Query(
      description="Категория товара",
    ),
  ] = None,
  in_stock: Annotated[
    bool | None,
    Query(
      description="Наличие товара на складе",
    ),
  ] = None,
  limit: Annotated[
    int,
    Query(
      ge=1,
      le=100,
    ),
  ] = 50,
  offset: Annotated[
    int,
    Query(
      ge=0,
      le=2**63 - 1,
    ),
  ] = 0,
) -> list[InventoryOut]:
  return await store_service.get_inventory(
    db,
    game_id,
    store_id,
    search=search,
    category=category,
    in_stock=in_stock,
    limit=limit,
    offset=offset,
  )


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
        "Недостаточно денег или места на складе, товар недоступен либо операция запрещена"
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
      "description": ("Недостаточно товара на складе, товар недоступен либо операция запрещена"),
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


@router.get(
  "/{store_id}/withdrawal",
  response_model=WithdrawalInfoOut,
  summary="Get withdrawal info",
  description="Получение доступной суммы вывода и личных денег игрока.",
  responses={
    404: {
      "description": "Игра или магазин не найдены",
    },
    409: {
      "description": "Игра или магазин неактивны",
    },
  },
)
async def get_withdrawal_info(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
) -> WithdrawalInfoOut:
  async with db.begin():
    return await store_service.get_withdrawal_info(
      db,
      game_id,
      store_id,
    )


@router.post(
  "/{store_id}/withdrawal",
  response_model=WithdrawalOut,
  status_code=status.HTTP_200_OK,
  summary="Withdraw money",
  description="Вывод части заработанных денег из кассы магазина игроку.",
  responses={
    404: {
      "description": "Игра или магазин не найдены",
    },
    409: {
      "description": (
        "Превышен лимит вывода, операция запрещена "
        "или идентификатор запроса уже использован"
      ),
    },
  },
)
async def withdraw_money(
  game_id: GameId,
  store_id: StoreId,
  data: WithdrawalCreate,
  db: DB,
) -> WithdrawalOut:
  async with db.begin():
    return await store_service.withdraw_money(
      db,
      game_id,
      store_id,
      data,
    )