from typing import Annotated

from fastapi import APIRouter, Query

from ...dependencies import DB, GameId, StoreId
from ...schemas.finance import (
  FinancialPeriod,
  FinancialReportOut,
  ReconciliationOut,
)
from ...services import store as store_service

router = APIRouter()


@router.get(
  "/{store_id}/finance",
  response_model=FinancialReportOut,
  summary="Get financial report",
  description=(
    "Финансовый отчёт магазина за выбранный период. "
    "Расходы включают закупки, аренду, доставку и улучшения. "
    "Вывод денег игроком учитывается отдельно. "
    "Финансовый результат равен выручке за вычетом расходов. "
    "Все денежные значения указаны в копейках."
  ),
  responses={
    404: {
      "description": "Магазин не найден",
    },
    422: {
      "description": "Некорректный период отчёта",
    },
  },
)
async def get_financial_report(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
  period: Annotated[FinancialPeriod, Query()],
) -> FinancialReportOut:
  return await store_service.get_financial_report(
    db,
    game_id,
    store_id,
    period,
  )


@router.get(
  "/{store_id}/finance/reconciliation",
  response_model=ReconciliationOut,
  summary="Reconcile store finances",
  description=(
    "Сверка текущего баланса магазина с журналом операций "
    "за всё время существования торговой точки. "
    "Проверяется последовательность балансов, стартовый капитал "
    "и соответствие сумм операций товарным позициям."
  ),
  responses={
    404: {
      "description": "Магазин не найден",
    },
  },
)
async def reconcile_store(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
) -> ReconciliationOut:
  return await store_service.reconcile_store(
    db,
    game_id,
    store_id,
  )
