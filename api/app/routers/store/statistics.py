from typing import Annotated

from fastapi import APIRouter, Path, Query

from ...dependencies import DB, GameId, StoreId
from ...schemas.statistics import (
  ProductStatisticsOut,
  StatisticsFilters,
  StoreStatisticsOut,
)
from ...services import store as store_service

router = APIRouter()

Filters = Annotated[StatisticsFilters, Query()]
ProductId = Annotated[
  int,
  Path(gt=0, le=2**63 - 1, description="Идентификатор товара"),
]


@router.get(
  "/{store_id}/statistics",
  response_model=StoreStatisticsOut,
  summary="Get store statistics",
  description=(
    "Статистика завершённых дней и итоги за весь период в копейках. "
    "Расходы включают закупки, оплату аренды и пеней, доставку и улучшения. "
    "Вывод денег учитывается отдельно. Конверсия рассчитана по посетителям симуляции."
  ),
  responses={
    404: {"description": "Магазин не найден"},
    422: {"description": "Некорректный период или параметры пагинации"},
  },
)
async def get_store_statistics(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
  filters: Filters,
) -> StoreStatisticsOut:
  result = await store_service.get_statistics(db, game_id, store_id, filters)
  return StoreStatisticsOut.model_validate(result)


@router.get(
  "/{store_id}/statistics/products/{product_id}",
  response_model=ProductStatisticsOut,
  summary="Get product statistics",
  description=(
    "Продажи, закупки, остатки и спрос за завершённые дни. "
    "Спрос включает все продажи и недостающие товары из корзин покупателей. "
    "Денежный результат товара равен выручке за вычетом закупок за период."
  ),
  responses={
    404: {"description": "Магазин не найден"},
    409: {"description": "В магазине нет такой складской позиции"},
    422: {"description": "Некорректный период или параметры пагинации"},
  },
)
async def get_product_statistics(
  game_id: GameId,
  store_id: StoreId,
  product_id: ProductId,
  db: DB,
  filters: Filters,
) -> ProductStatisticsOut:
  result = await store_service.get_statistics(db, game_id, store_id, filters, product_id)
  return ProductStatisticsOut.model_validate(result)
