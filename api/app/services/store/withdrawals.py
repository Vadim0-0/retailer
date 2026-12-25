from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...config import settings
from ...enums import OperationSource, OperationType
from ...models import Operation, Store
from ...schemas.withdrawal import (
  WithdrawalCreate,
  WithdrawalInfoOut,
  WithdrawalOut,
)
from ..game import get_active_game
from .exceptions import (
  OperationRequestConflictError,
  WithdrawalLimitExceededError,
)
from .helpers import (
  get_operation_by_request_id,
  get_store_model,
  validate_store_active,
)


async def get_minimum_balance(
  db: AsyncSession,
  store_id: int,
) -> int:
  statement = select(Operation.amount).where(
    Operation.store_id == store_id,
    Operation.type == OperationType.INITIAL_BALANCE,
  )

  result = await db.execute(statement)

  initial_balance = result.scalar_one()

  return max(
    initial_balance,
    settings.game_minimum_withdrawal_reserve,
  )


async def get_withdrawn_totals(
  db: AsyncSession,
  game_id: int,
  store_id: int,
) -> tuple[int, int]:
  statement = (
    select(
      func.coalesce(
        func.sum(-Operation.amount).filter(
          Operation.store_id == store_id,
        ),
        0,
      ).label("store_withdrawn"),
      func.coalesce(
        func.sum(-Operation.amount),
        0,
      ).label("player_withdrawn"),
    )
    .join(Store, Store.id == Operation.store_id)
    .where(
      Store.game_id == game_id,
      Operation.type == OperationType.WITHDRAWAL,
    )
  )

  result = await db.execute(statement)

  store_withdrawn, player_withdrawn = result.one()

  return int(store_withdrawn), int(player_withdrawn)


async def get_withdrawal_info(
  db: AsyncSession,
  game_id: int,
  store_id: int,
) -> WithdrawalInfoOut:
  await get_active_game(
    db,
    game_id,
    for_update=True,
  )

  store = await get_store_model(
    db,
    game_id,
    store_id,
  )

  validate_store_active(store)

  minimum_balance = await get_minimum_balance(
    db,
    store.id,
  )

  store_withdrawn, player_withdrawn = await get_withdrawn_totals(
    db,
    game_id,
    store.id,
  )

  available_amount = calculate_available_withdrawal(
    balance=store.balance,
    minimum_balance=minimum_balance,
    rent_debt=store.rent_debt,
  )

  return WithdrawalInfoOut(
    store_id=store.id,
    balance=store.balance,
    minimum_balance=minimum_balance,
    rent_debt=store.rent_debt,
    available_amount=available_amount,
    store_withdrawn=store_withdrawn,
    player_withdrawn=player_withdrawn,
  )


def validate_withdrawal_request(
  operation: Operation,
  data: WithdrawalCreate,
) -> None:
  if (
    operation.request_id != data.request_id
    or operation.type != OperationType.WITHDRAWAL
    or operation.source != OperationSource.PLAYER
    or operation.amount != -data.amount
  ):
    raise OperationRequestConflictError(
      data.request_id,
    )


def calculate_available_withdrawal(
  balance: int,
  minimum_balance: int,
  rent_debt: int,
) -> int:
  return max(
    0,
    balance - minimum_balance - rent_debt,
  )


def validate_withdrawal_amount(
  balance: int,
  minimum_balance: int,
  rent_debt: int,
  amount: int,
) -> None:
  available = calculate_available_withdrawal(
    balance=balance,
    minimum_balance=minimum_balance,
    rent_debt=rent_debt,
  )

  if amount > available:
    raise WithdrawalLimitExceededError(
      available=available,
      required=amount,
      minimum_balance=minimum_balance,
    )


async def withdraw_money(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  data: WithdrawalCreate,
) -> WithdrawalOut:
  game = await get_active_game(
    db,
    game_id,
    for_update=True,
  )

  store = await get_store_model(
    db,
    game_id,
    store_id,
    for_update=True,
  )

  existing_operation = await get_operation_by_request_id(
    db,
    store.id,
    data.request_id,
  )

  if existing_operation is not None:
    validate_withdrawal_request(
      operation=existing_operation,
      data=data,
    )

    return WithdrawalOut.model_validate(
      existing_operation,
    )

  validate_store_active(store)

  minimum_balance = await get_minimum_balance(
    db,
    store.id,
  )

  validate_withdrawal_amount(
    balance=store.balance,
    minimum_balance=minimum_balance,
    rent_debt=store.rent_debt,
    amount=data.amount,
  )

  balance_before = store.balance
  balance_after = balance_before - data.amount

  operation = Operation(
    store_id=store.id,
    request_id=data.request_id,
    game_day=game.current_day,
    type=OperationType.WITHDRAWAL,
    source=OperationSource.PLAYER,
    amount=-data.amount,
    balance_before=balance_before,
    balance_after=balance_after,
    description="Вывод денег игроком",
    items=[],
  )

  store.balance = balance_after

  game.updated_at = func.now()

  db.add(operation)

  await db.flush()

  return WithdrawalOut.model_validate(operation)
