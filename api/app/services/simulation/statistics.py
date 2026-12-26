from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...enums import OperationType
from ...models import (
  DailyProductStatistic,
  DailyStatistic,
  Inventory,
  Operation,
  OperationItem,
)
from ...schemas.customer import CustomersPreviewOut
from ...schemas.finance import FinancialReportOut
from .exceptions import DayConflictError


async def save_day_statistics(
  db: AsyncSession,
  report: FinancialReportOut,
  preview: CustomersPreviewOut,
) -> None:
  store_id = report.store_id
  day = preview.game_day

  positions = await db.execute(
    select(Inventory.id, Inventory.product_id, Inventory.quantity).where(
      Inventory.store_id == store_id
    )
  )
  stats = {
    position.product_id: DailyProductStatistic(
      inventory_id=position.id,
      game_day=day,
      opening_quantity=position.quantity,
      closing_quantity=position.quantity,
      sold_quantity=0,
      sales_count=0,
      revenue=0,
      purchased_quantity=0,
      purchases_count=0,
      purchase_cost=0,
      requested_quantity=0,
      lost_quantity=0,
      stockout_count=0,
    )
    for position in positions
  }

  for customer in preview.customers:
    for basket_item in customer.items:
      if basket_item.lost_quantity > 0:
        row = stats[basket_item.product_id]
        row.lost_quantity += basket_item.lost_quantity
        row.stockout_count += 1

  stmt = (
    select(Operation.type, OperationItem)
    .join_from(Operation, OperationItem)
    .where(
      Operation.store_id == store_id,
      Operation.game_day == day,
      Operation.type.in_([OperationType.SALE, OperationType.PURCHASE]),
    )
    .order_by(Operation.id)
    .execution_options(yield_per=1000)
  )

  sales_count = 0
  last_sale_id = None
  rows = await db.stream(stmt)
  try:
    async for kind, item in rows:
      row = stats.get(item.product_id)
      if row is None:
        raise DayConflictError(day, f"Нет позиции товара {item.product_id}")

      # До запуска симуляции игрок мог провести ручные операции.
      if row.sales_count == 0 and row.purchases_count == 0:
        row.opening_quantity = item.quantity_before

      expected = row.opening_quantity + row.purchased_quantity - row.sold_quantity
      is_sale = kind == OperationType.SALE
      delta = -item.quantity if is_sale else item.quantity
      if item.quantity_before != expected or item.quantity_after != expected + delta:
        raise DayConflictError(day, f"Ошибка остатков в операции {item.operation_id}")

      if is_sale:
        # Строки одного чека идут подряд благодаря сортировке по Operation.id.
        if item.operation_id != last_sale_id:
          sales_count += 1
          last_sale_id = item.operation_id
        row.sold_quantity += item.quantity
        row.sales_count += 1
        row.revenue += item.total_price
      else:
        row.purchased_quantity += item.quantity
        row.purchases_count += 1
        row.purchase_cost += item.total_price
  finally:
    await rows.close()

  previous = await db.execute(
    select(
      DailyProductStatistic.inventory_id,
      DailyProductStatistic.closing_quantity,
    )
    .join(Inventory)
    .where(
      Inventory.store_id == store_id,
      DailyProductStatistic.game_day == day - 1,
    )
  )

  previous_closing = dict(previous.tuples().all())

  for product_id, row in stats.items():
    expected_opening = previous_closing.get(row.inventory_id)

    if expected_opening is not None and row.opening_quantity != expected_opening:
      raise DayConflictError(
        day,
        (
          f"Не сходится начальный остаток товара {product_id}. "
          f"Ожидалось {expected_opening}, "
          f"получено {row.opening_quantity}"
        ),
      )

    row.requested_quantity = row.sold_quantity + row.lost_quantity

    if row.opening_quantity + row.purchased_quantity - row.sold_quantity != row.closing_quantity:
      raise DayConflictError(
        day,
        f"Не сходится остаток товара {product_id}",
      )

  if (
    sum(r.revenue for r in stats.values()) != report.revenue
    or sum(r.purchase_cost for r in stats.values()) != report.purchases
  ):
    raise DayConflictError(day, f"Не сходятся суммы по товарам магазина {store_id}")

  db.add(
    DailyStatistic(
      store_id=store_id,
      game_day=day,
      revenue=report.revenue,
      expenses=report.expenses,
      withdrawals=report.withdrawals,
      customers_count=preview.customers_count,
      missed_customers=preview.missed_customers,
      sales_count=sales_count,
      sold_items=sum(r.sold_quantity for r in stats.values()),
    )
  )
  db.add_all(list(stats.values()))
  await db.flush()
