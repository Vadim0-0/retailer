from typing import Annotated

from fastapi import APIRouter, Query, status

from ...dependencies import DB, GameId, StoreId
from ...schemas.rent import (
  RentHistoryOut,
  RentInfoOut,
  RentPaymentCreate,
  RentPaymentOut,
)
from ...services import store as store_service

router = APIRouter()


@router.get(
  "/{store_id}/rent",
  response_model=RentInfoOut,
  summary="Get rent info",
  description=(
    "Получение стоимости аренды, задолженности, "
    "пени и доступной суммы погашения."
  ),
  responses={
    404: {
      "description": "Магазин не найден",
    },
  },
)
async def get_rent_info(
  game_id: GameId,
  store_id: StoreId,
  db: DB,
) -> RentInfoOut:
  return await store_service.get_rent_info(
    db,
    game_id,
    store_id,
  )


@router.post(
  "/{store_id}/rent/payment",
  response_model=RentPaymentOut,
  status_code=status.HTTP_200_OK,
  summary="Pay rent",
  description=(
    "Полное или частичное погашение задолженности по аренде. "
    "Сначала погашается пеня, затем основной долг."
  ),
  responses={
    404: {
      "description": "Игра или магазин не найдены",
    },
    409: {
      "description": (
        "Недостаточно денег, превышена задолженность "
        "или операция запрещена"
      ),
    },
  },
)
async def pay_rent(
  game_id: GameId,
  store_id: StoreId,
  data: RentPaymentCreate,
  db: DB,
) -> RentPaymentOut:
  async with db.begin():
    return await store_service.pay_rent(
      db,
      game_id,
      store_id,
      data,
    )


@router.get(
  "/{store_id}/rent/accruals",
  response_model=RentHistoryOut,
  summary="Get rent accruals",
  description="История начислений аренды и пени.",
  responses={
    404: {
      "description": "Магазин не найден",
    },
  },
)
async def get_rent_history(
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
      le=2**31 - 1,
    ),
  ] = None,
) -> RentHistoryOut:
  return await store_service.get_rent_history(
    db,
    game_id,
    store_id,
    limit=limit,
    cursor=cursor,
  )


