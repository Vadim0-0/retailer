from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from ...dependencies import DB, GameId, StoreId
from ...schemas.automation import (
  AutomationOut,
  LogsOut,
  RuleOut,
  RulePut,
)
from ...services import store as store_service

router = APIRouter()


@router.get(
  "/{store_id}/automation",
  response_model=AutomationOut,
  summary="Get automation rules",
  description=(
    "Получение правил автоматической закупки товаров и информации о доступности автоматизации."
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
async def get_automation(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
) -> AutomationOut:
  return await store_service.get_automation(
    db,
    game_id,
    store_id,
  )


@router.put(
  "/{store_id}/automation/rules/{product_id}",
  response_model=RuleOut,
  status_code=status.HTTP_200_OK,
  summary="Configure automatic purchase",
  description=(
    "Создание или изменение правила автоматической закупки. "
    "Активация доступна после улучшения ларька до магазина. "
    "Закупка выполняется в конце игрового дня, если остаток "
    "меньше либо равен установленному порогу."
  ),
  responses={
    404: {
      "description": "Игра или магазин не найдены",
    },
    409: {
      "description": (
        "Автоматизация недоступна, товар отсутствует или параметры несовместимы с магазином"
      ),
    },
    422: {
      "description": "Некорректные параметры правила",
    },
  },
)
async def put_rule(
  game_id: GameId,
  store_id: StoreId,
  product_id: Annotated[
    int,
    Path(
      gt=0,
      le=2**63 - 1,
    ),
  ],
  data: RulePut,
  db: DB,
) -> RuleOut:
  async with db.begin():
    return await store_service.put_rule(
      db,
      game_id,
      store_id,
      product_id,
      data,
    )


@router.get(
  "/{store_id}/automation/logs",
  response_model=LogsOut,
  summary="Get automation logs",
  description=(
    "История выполнения автоматических закупок "
    "с причинами пропусков и изменениями остатков и денег."
  ),
  responses={
    404: {
      "description": "Магазин не найден",
    },
  },
)
async def get_logs(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
  limit: Annotated[
    int,
    Query(
      ge=1,
      le=100,
    ),
  ] = 30,
  cursor: Annotated[
    int | None,
    Query(
      ge=1,
      le=2**63 - 1,
    ),
  ] = None,
) -> LogsOut:
  return await store_service.get_logs(
    db,
    game_id,
    store_id,
    limit=limit,
    cursor=cursor,
  )
