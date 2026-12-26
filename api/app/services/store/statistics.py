from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import DailyProductStatistic, DailyStatistic, Game, Inventory, Store
from ...schemas.statistics import ProductTotals, StatisticsFilters, StoreTotals
from .exceptions import FuturePeriodError, ProductUnavailableError, StoreNotFoundError


async def get_statistics(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  filters: StatisticsFilters,
  product_id: int | None = None,
) -> dict[str, object]:
  current_day = await db.scalar(
    select(Game.current_day)
    .join(Store, Store.game_id == Game.id)
    .where(Game.id == game_id, Store.id == store_id)
  )
  if current_day is None:
    raise StoreNotFoundError(store_id)

  end = filters.day_to or current_day
  if filters.day_from > current_day or end > current_day:
    raise FuturePeriodError(current_day)

  if product_id is None:
    model = DailyStatistic
    scope = DailyStatistic.store_id == store_id
    fields = StoreTotals.model_fields
  else:
    inventory_id = await db.scalar(
      select(Inventory.id).where(
        Inventory.store_id == store_id,
        Inventory.product_id == product_id,
      )
    )
    if inventory_id is None:
      raise ProductUnavailableError(product_id)
    model = DailyProductStatistic
    scope = DailyProductStatistic.inventory_id == inventory_id
    fields = ProductTotals.model_fields

  day = model.game_day
  conditions = (scope, day.between(filters.day_from, min(end, current_day - 1)))

  # В схемах итогов суммируются только исходные поля, производные вычисляет Pydantic.
  result = await db.execute(
    select(
      func.count(day).label("days_count"),
      func.min(day).label("first_day"),
      func.max(day).label("last_day"),
      *[func.coalesce(func.sum(getattr(model, name)), 0).label(name) for name in fields],
    ).where(*conditions)
  )
  summary = result.mappings().one()

  # Курсор ограничивает выдачу по дням, сохраняя итоги за весь период.
  stmt = select(model).where(*conditions)
  if filters.cursor is not None:
    stmt = stmt.where(day < filters.cursor)

  rows = list(await db.scalars(stmt.order_by(day.desc()).limit(filters.limit + 1)))
  days = rows[: filters.limit]

  return {
    "store_id": store_id,
    "product_id": product_id,
    "days_count": summary["days_count"],
    "first_day": summary["first_day"],
    "last_day": summary["last_day"],
    "totals": {name: int(summary[name]) for name in fields},
    "days": days,
    "next_cursor": days[-1].game_day if len(rows) > filters.limit else None,
  }
