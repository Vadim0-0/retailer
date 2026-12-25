from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...enums import OperationSource, OperationType
from ...models import Game, Operation, RentAccrual, Store
from ...schemas.rent import (
  RentAccrualOut,
  RentHistoryOut,
  RentInfoOut,
  RentPaymentCreate,
  RentPaymentOut,
)
from ..game import get_active_game
from .exceptions import (
  OperationRequestConflictError,
  RentOverpaymentError,
  StoreNotFoundError,
)
from .helpers import (
  get_operation_by_request_id,
  get_store_model,
  validate_balance,
  validate_store_active,
)


async def get_rent_info(
  db: AsyncSession,
  game_id: int,
  store_id: int,
) -> RentInfoOut:
  statement = (
    select(
      Store.id.label("store_id"),
      Store.balance,
      Store.daily_rent,
      Store.rent_principal,
      Store.rent_penalty,
      Store.rent_penalty_bps,
      Store.is_active.label("store_is_active"),
      Game.is_active.label("game_is_active"),
    )
    .join(
      Game,
      Game.id == Store.game_id,
    )
    .where(
      Store.id == store_id,
      Store.game_id == game_id,
    )
  )

  result = await db.execute(statement)

  row = result.mappings().one_or_none()

  if row is None:
    raise StoreNotFoundError(store_id)

  return RentInfoOut.model_validate(row)


async def get_rent_history(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  *,
  limit: int = 30,
  cursor: int | None = None,
) -> RentHistoryOut:
  await get_store_model(
    db,
    game_id,
    store_id,
  )

  statement = select(RentAccrual).where(
    RentAccrual.store_id == store_id,
  )

  if cursor is not None:
    statement = statement.where(
      RentAccrual.game_day < cursor,
    )

  statement = (
    statement
    .order_by(
      RentAccrual.game_day.desc(),
    )
    .limit(limit + 1)
  )

  result = await db.scalars(statement)

  rows = result.all()

  visible = rows[:limit]

  next_cursor = None

  if len(rows) > limit:
    next_cursor = visible[-1].game_day

  return RentHistoryOut(
    accruals=[
      RentAccrualOut.model_validate(row)
      for row in visible
    ],
    next_cursor=next_cursor,
  )



async def pay_rent(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  data: RentPaymentCreate,
) -> RentPaymentOut:
  game = await get_active_game(
    db,
    game_id,
    for_update=True,
  )

  store = await get_store_model(
    db,
    game.id,
    store_id,
    for_update=True,
  )

  existing_operation = await get_operation_by_request_id(
    db,
    store.id,
    data.request_id,
  )

  if existing_operation is not None:
    if (
      existing_operation.type != OperationType.RENT
      or existing_operation.source != OperationSource.PLAYER
      or existing_operation.rent_penalty_paid is None
      or existing_operation.amount != -data.amount
    ):
      raise OperationRequestConflictError(
        data.request_id,
      )

    return RentPaymentOut.model_validate(
      existing_operation,
    )

  validate_store_active(store)

  if data.amount > store.rent_debt:
    raise RentOverpaymentError(
      debt=store.rent_debt,
      requested=data.amount,
    )

  validate_balance(
    available=store.balance,
    required=data.amount,
  )

  penalty_paid = min(
    store.rent_penalty,
    data.amount,
  )

  principal_paid = data.amount - penalty_paid

  balance_before = store.balance

  store.rent_penalty -= penalty_paid

  store.rent_principal -= principal_paid

  store.balance -= data.amount

  operation = Operation(
    store_id=store.id,
    request_id=data.request_id,
    game_day=game.current_day,
    type=OperationType.RENT,
    source=OperationSource.PLAYER,
    amount=-data.amount,
    rent_penalty_paid=penalty_paid,
    balance_before=balance_before,
    balance_after=store.balance,
    description="Погашение задолженности по аренде",
    items=[],
  )

  game.updated_at = func.now()

  db.add(operation)

  await db.flush()

  return RentPaymentOut.model_validate(operation)



