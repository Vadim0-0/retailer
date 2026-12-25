from sqlalchemy import (
  Numeric,
  and_,
  case,
  cast,
  func,
  or_,
  select,
)
from sqlalchemy.ext.asyncio import AsyncSession

from ...enums import OperationType
from ...models import Game, Operation, OperationItem, Store, RentAccrual
from ...schemas.finance import ReconciliationOut
from .exceptions import StoreNotFoundError



async def reconcile_store(
  db: AsyncSession,
  game_id: int,
  store_id: int,
) -> ReconciliationOut:
  delta = OperationItem.quantity_after - OperationItem.quantity_before

  wrong_direction = or_(
    and_(
      Operation.type == OperationType.PURCHASE,
      delta != OperationItem.quantity,
    ),
    and_(
      Operation.type == OperationType.SALE,
      delta != -OperationItem.quantity,
    ),
  )

  lines = (
    select(
      OperationItem.operation_id,
      func.bool_or(
        wrong_direction,
      ).label("wrong_direction"),
      func.sum(cast(OperationItem.unit_price, Numeric) * OperationItem.quantity).label("total"),
    )
    .join(
      Operation,
      Operation.id == OperationItem.operation_id,
    )
    .where(
      Operation.store_id == store_id,
    )
    .group_by(
      OperationItem.operation_id,
    )
    .subquery()
  )

  journal = (
    select(
      Operation.id,
      Operation.store_id,
      Operation.game_day,
      Operation.type,
      Operation.amount,
      Operation.balance_before,
      Operation.balance_after,
      Operation.rent_penalty_paid,
      func.lag(
        Operation.balance_after,
      )
      .over(
        order_by=(
          Operation.game_day,
          Operation.id,
        ),
      )
      .label("previous_balance"),
    )
    .where(
      Operation.store_id == store_id,
    )
    .subquery()
  )

  op = journal.c

  initial = op.type == OperationType.INITIAL_BALANCE

  bad_chain = and_(
    op.id.is_not(None),
    or_(
      op.balance_before
      != func.coalesce(
        op.previous_balance,
        0,
      ),
      op.balance_after != op.balance_before + op.amount,
      and_(
        op.previous_balance.is_(None),
        op.type != OperationType.INITIAL_BALANCE,
      ),
      and_(
        op.previous_balance.is_not(None),
        initial,
      ),
      op.game_day < Store.opened_day,
      op.game_day > Game.current_day,
      and_(
        initial,
        op.game_day != Store.opened_day,
      ),
    ),
  )

  trade = op.type.in_(
    [
      OperationType.PURCHASE,
      OperationType.SALE,
    ]
  )

  bad_items = or_(
    func.coalesce(
      lines.c.total,
      0,
    )
    != case(
      (
        trade,
        func.abs(op.amount),
      ),
      else_=0,
    ),
    lines.c.wrong_direction.is_(True),
  )

  def accrued(column):
    return (
      select(
        func.coalesce(
          func.sum(column),
          0,
        )
      )
      .where(
        RentAccrual.store_id == store_id,
      )
      .scalar_subquery()
    )

  new_payment = and_(
    op.type == OperationType.RENT,
    op.rent_penalty_paid.is_not(None),
  )

  paid = func.coalesce(
    func.sum(-op.amount).filter(
      new_payment,
    ),
    0,
  )

  fees_paid = func.coalesce(
    func.sum(op.rent_penalty_paid).filter(
      new_payment,
    ),
    0,
  )

  statement = (
    select(
      Store.id.label("store_id"),
      Store.balance.label("store_balance"),
      Store.rent_principal.label(
        "rent_principal",
      ),

      Store.rent_penalty.label(
        "rent_penalty",
      ),

      (
        accrued(RentAccrual.rent_amount)
        - paid
        + fees_paid
      ).label("ledger_principal"),

      (
        accrued(RentAccrual.penalty_amount)
        - fees_paid
      ).label("ledger_penalty"),
      func.coalesce(
        func.sum(op.amount),
        0,
      ).label("ledger_balance"),
      func.count(
        op.id,
      ).label("operations_count"),
      func.count(
        op.id,
      )
      .filter(
        initial,
      )
      .label("initial_count"),
      func.count(
        op.id,
      )
      .filter(
        bad_chain,
      )
      .label("chain_errors"),
      func.count(
        op.id,
      )
      .filter(
        bad_items,
      )
      .label("item_errors"),
      func.min(
        op.id,
      )
      .filter(
        or_(
          bad_chain,
          bad_items,
        ),
      )
      .label("example_error_id"),
    )
    .select_from(Store)
    .join(
      Game,
      Game.id == Store.game_id,
    )
    .outerjoin(
      journal,
      op.store_id == Store.id,
    )
    .outerjoin(
      lines,
      lines.c.operation_id == op.id,
    )
    .where(
      Store.id == store_id,
      Store.game_id == game_id,
    )
    .group_by(
      Store.id,
      Store.balance,
      Store.opened_day,
      Store.rent_principal,
      Store.rent_penalty,
      Game.current_day,
    )
  )

  result = await db.execute(statement)

  row = result.mappings().one_or_none()

  if row is None:
    raise StoreNotFoundError(store_id)

  return ReconciliationOut.model_validate(row)
