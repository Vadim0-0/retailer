from typing import Annotated

from fastapi import APIRouter, Query, status

from ...dependencies import DB, GameId, StoreId
from ...enums import ProductCategory
from ...schemas.inventory import InventoryOut
from ...schemas.pricing import PricesOut, PricesUpdate
from ...services import store as store_service

router = APIRouter()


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


@router.patch(
  "/{store_id}/inventory/prices",
  response_model=PricesOut,
  status_code=status.HTTP_200_OK,
  summary="Update product prices",
  description=(
    "Изменение цен продажи одного или нескольких товаров. "
    "Все цены передаются в копейках. "
    "Передача null вместо цены возвращает базовую цену товара. "
    "Изменения применяются одновременно ко всем позициям. "
    "Ранее проведённые операции сохраняют исходные цены."
  ),
  responses={
    404: {
      "description": "Игра или магазин не найдены",
    },
    409: {
      "description": "Товар недоступен или цена уже изменилась",
    },
    422: {
      "description": "Некорректные данные или превышена максимальная цена",
    },
  },
)
async def update_prices(
  game_id: GameId,
  store_id: StoreId,
  data: PricesUpdate,
  db: DB,
) -> PricesOut:
  async with db.begin():
    return await store_service.update_prices(
      db,
      game_id,
      store_id,
      data,
    )
