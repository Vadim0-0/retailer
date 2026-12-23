from fastapi import APIRouter, status

from ...dependencies import DB, GameId, StoreId
from ...schemas.withdrawal import (
  WithdrawalCreate,
  WithdrawalInfoOut,
  WithdrawalOut,
)
from ...services import store as store_service

router = APIRouter()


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