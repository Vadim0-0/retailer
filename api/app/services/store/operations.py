from sqlalchemy import or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...models import Operation, OperationItem, Product
from ...schemas.operation_history import (
  HistoryOperationOut,
  OperationFilters,
  OperationHistoryOut,
)
from .helpers import get_store_model


async def get_operations(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  filters: OperationFilters,
) -> OperationHistoryOut:
  await get_store_model(
    db,
    game_id,
    store_id,
  )

  statement = select(Operation).where(
    Operation.store_id == store_id,
  )

  if filters.operation_id is not None:
    statement = statement.where(
      Operation.id == filters.operation_id,
    )

  if filters.type is not None:
    statement = statement.where(
      Operation.type == filters.type,
    )

  if filters.source is not None:
    statement = statement.where(
      Operation.source == filters.source,
    )

  if filters.day_from is not None:
    statement = statement.where(
      Operation.game_day >= filters.day_from,
    )

  if filters.day_to is not None:
    statement = statement.where(
      Operation.game_day <= filters.day_to,
    )

  if filters.product_id is not None:
    statement = statement.where(
      Operation.items.any(
        OperationItem.product_id == filters.product_id,
      )
    )

  if text := filters.search:
    product_match = OperationItem.product.has(
      or_(
        Product.name.icontains(
          text,
          autoescape=True,
        ),
        Product.sku.icontains(
          text,
          autoescape=True,
        ),
      )
    )

    statement = statement.where(
      or_(
        Operation.description.icontains(
          text,
          autoescape=True,
        ),
        Operation.items.any(product_match),
      )
    )

  if filters.cursor_values is not None:
    statement = statement.where(
      tuple_(
        Operation.game_day,
        Operation.id,
      )
      < filters.cursor_values
    )

  statement = (
    statement.options(
      selectinload(
        Operation.items,
      ).joinedload(
        OperationItem.product,
      ),
    )
    .order_by(
      Operation.game_day.desc(),
      Operation.id.desc(),
    )
    .limit(filters.limit + 1)
  )

  result = await db.scalars(statement)

  rows = result.all()

  visible = rows[: filters.limit]

  next_cursor = None

  if len(rows) > filters.limit:
    last = visible[-1]

    next_cursor = f"{last.game_day}:{last.id}"

  return OperationHistoryOut(
    operations=[HistoryOperationOut.model_validate(operation) for operation in visible],
    next_cursor=next_cursor,
  )
