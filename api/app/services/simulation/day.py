from uuid import uuid7

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...enums import OperationSource
from ...models import Game, Operation, Store
from ...schemas.automation import LogOut
from ...schemas.day import (
  DayOut,
  RunDayIn,
  StoreDayOut,
)
from ...schemas.finance import FinancialPeriod
from ..game import get_active_game
from ..store.finance import get_financial_report
from ..store.sales import apply_sale
from .automation import run_auto_purchases
from .baskets import build_sale_request
from .customers import (
  generate_customers,
  get_customer_inventory,
)
from .exceptions import DayConflictError
from .rent import accrue_rent
from .statistics import save_day_statistics


async def run_store_day(
  db: AsyncSession,
  game: Game,
  store: Store,
) -> StoreDayOut:
  day = game.current_day

  balance_before_run = store.balance

  last_balance = await db.scalar(
    select(Operation.balance_after)
    .where(
      Operation.store_id == store.id,
    )
    .order_by(
      Operation.game_day.desc(),
      Operation.id.desc(),
    )
    .limit(1)
  )

  if last_balance != store.balance:
    raise DayConflictError(
      current_day=day,
      detail=(f"Входящий баланс магазина {store.id} расходится с последней операцией"),
    )

  positions = await get_customer_inventory(
    db,
    store,
    for_update=True,
  )

  inventory = {position.product_id: position for position in positions}

  preview = generate_customers(
    game=game,
    store=store,
    positions=positions,
  )

  sales_count = 0
  sold_quantity = 0
  revenue = 0

  for customer in preview.customers:
    sale_data = build_sale_request(
      customer=customer,
      request_id=uuid7(),
    )

    if sale_data is None:
      continue

    operation = apply_sale(
      store=store,
      game_day=day,
      inventory=inventory,
      data=sale_data,
      source=OperationSource.SIMULATION,
    )

    db.add(operation)

    sales_count += 1

    sold_quantity += sum(item.quantity for item in operation.items)

    revenue += operation.amount

  rent_accrual = accrue_rent(
    db=db,
    store=store,
    day=day,
  )

  await db.flush()

  automation_logs = await run_auto_purchases(
    db=db,
    store=store,
    day=day,
  )

  report = await get_financial_report(
    db=db,
    game_id=game.id,
    store_id=store.id,
    period=FinancialPeriod(
      day_from=day,
      day_to=day,
    ),
  )

  if report.difference != 0 or report.closing_balance != store.balance:
    raise DayConflictError(
      current_day=day,
      detail=(f"Баланс магазина {store.id} расходится с журналом операций"),
    )

  await save_day_statistics(
    db=db,
    report=report,
    preview=preview,
  )

  return StoreDayOut(
    store_id=store.id,
    customers_count=preview.customers_count,
    sales_count=sales_count,
    missed_customers=preview.customers_count - sales_count,
    sold_quantity=sold_quantity,
    lost_quantity=preview.lost_quantity,
    simulation_revenue=revenue,
    rent_accrued=rent_accrual.rent_amount,
    penalty_accrued=rent_accrual.penalty_amount,
    rent_paid=report.rent,
    rent_debt_before=rent_accrual.debt_before,
    rent_debt_after=rent_accrual.debt_after,
    balance_before_run=balance_before_run,
    balance_after_run=store.balance,
    finance=report,
    automation_logs=[LogOut.model_validate(log) for log in automation_logs],
  )


async def run_day(
  db: AsyncSession,
  game_id: int,
  data: RunDayIn,
) -> DayOut:
  game = await get_active_game(
    db,
    game_id,
    for_update=True,
  )

  day = game.current_day

  if data.expected_day != day:
    raise DayConflictError(
      current_day=day,
      detail=("Номер игрового дня изменился. Обновите состояние игры."),
    )

  statement = (
    select(Store)
    .where(
      Store.game_id == game.id,
      Store.is_active.is_(True),
      Store.opened_day <= day,
    )
    .order_by(
      Store.id,
    )
    .with_for_update(
      of=Store,
    )
    .execution_options(
      populate_existing=True,
    )
  )

  result = await db.scalars(statement)

  stores = result.all()

  if not stores:
    raise DayConflictError(
      current_day=day,
      detail="В игровой сессии нет открытых магазинов",
    )

  store_results: list[StoreDayOut] = []

  for store in stores:
    store_result = await run_store_day(
      db=db,
      game=game,
      store=store,
    )

    store_results.append(store_result)

  game.current_day = day + 1

  game.updated_at = func.now()

  await db.flush()

  return DayOut(
    game_id=game.id,
    completed_day=day,
    current_day=game.current_day,
    stores=store_results,
  )
