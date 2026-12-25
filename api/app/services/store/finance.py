from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from ...enums import OperationType
from ...models import (
  BranchOpening,
  Game,
  Operation,
  RentAccrual,
  Store,
)
from ...schemas.finance import (
  FinancialPeriod,
  FinancialReportOut,
)
from .exceptions import (
  FuturePeriodError,
  StoreNotFoundError,
)


async def get_financial_report(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  period: FinancialPeriod,
) -> FinancialReportOut:
  current_day = await db.scalar(
    select(Game.current_day)
    .join(
      Store,
      Store.game_id == Game.id,
    )
    .where(
      Game.id == game_id,
      Store.id == store_id,
    )
  )

  if current_day is None:
    raise StoreNotFoundError(store_id)

  start = period.day_from
  end = period.day_to or current_day

  if start > current_day or end > current_day:
    raise FuturePeriodError(current_day)

  def total(kind: OperationType):
    return func.coalesce(
      func.sum(Operation.amount).filter(
        Operation.type == kind,
      ),
      0,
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
        RentAccrual.game_day.between(
          start,
          end,
        ),
      )
      .scalar_subquery()
    )

  last_balance = (
    select(Operation.balance_after)
    .where(
      Operation.store_id == store_id,
      Operation.game_day <= end,
    )
    .order_by(
      Operation.game_day.desc(),
      Operation.id.desc(),
    )
    .limit(1)
    .correlate(None)
    .scalar_subquery()
  )

  previous_balance = (
    select(Operation.balance_after)
    .where(
      Operation.store_id == store_id,
      Operation.game_day < start,
    )
    .order_by(
      Operation.game_day.desc(),
      Operation.id.desc(),
    )
    .limit(1)
    .correlate(None)
    .scalar_subquery()
  )

  initial = aliased(Operation)

  incoming = aliased(BranchOpening)

  transfers_out = func.coalesce(
    func.sum(initial.amount),
    0,
  )

  transfers_in = func.coalesce(
    func.sum(Operation.amount).filter(
      incoming.operation_id.is_not(None),
    ),
    0,
  )

  statement = (
    select(
      transfers_in.label("transfers_in"),
      transfers_out.label("transfers_out"),
      func.coalesce(
        previous_balance,
        0,
      ).label("opening_balance"),
      func.count(
        Operation.id,
      ).label("operations_count"),
      (total(OperationType.INITIAL_BALANCE) - transfers_in).label("initial_capital"),
      total(
        OperationType.SALE,
      ).label("revenue"),
      (-total(OperationType.PURCHASE)).label("purchases"),
      (-total(OperationType.RENT)).label("rent"),
      (-total(OperationType.DELIVERY)).label("delivery"),
      (-total(OperationType.UPGRADE) - transfers_out).label("upgrades"),
      (-total(OperationType.WITHDRAWAL)).label("withdrawals"),
      func.coalesce(
        last_balance,
        0,
      ).label("recorded_closing_balance"),
      accrued(
        RentAccrual.rent_amount,
      ).label("rent_accrued"),
      accrued(
        RentAccrual.penalty_amount,
      ).label("penalty_accrued"),
    )
    .select_from(
      Operation,
    )
    .outerjoin(
      BranchOpening,
      BranchOpening.operation_id == Operation.id,
    )
    .outerjoin(
      initial,
      initial.id == BranchOpening.initial_operation_id,
    )
    .outerjoin(
      incoming,
      incoming.initial_operation_id == Operation.id,
    )
    .where(
      Operation.store_id == store_id,
      Operation.game_day.between(
        start,
        end,
      ),
    )
  )

  result = await db.execute(statement)

  row = result.mappings().one()

  return FinancialReportOut.model_validate(
    {
      **row,
      "store_id": store_id,
      "day_from": start,
      "day_to": end,
    }
  )
