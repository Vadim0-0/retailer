from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from ...models import Inventory, Operation, Store
from .exceptions import (
  InsufficientBalanceError,
  InsufficientCapacityError,
  StoreInactiveError,
  StoreNotFoundError,
)


async def get_store_model(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  *,
  for_update: bool = False,
  with_inventory: bool = False,
) -> Store:
  statement = select(Store).where(
    Store.id == store_id,
    Store.game_id == game_id,
  )

  if for_update:
    statement = statement.with_for_update(
      of=Store,
    )

  if with_inventory:
    statement = statement.options(
      joinedload(
        Store.inventory_items,
      ).joinedload(
        Inventory.product,
      ),
    )

  statement = statement.execution_options(
    populate_existing=True,
  )

  result = await db.execute(statement)

  store = result.unique().scalar_one_or_none()

  if store is None:
    raise StoreNotFoundError(store_id)

  return store


def validate_store_active(
  store: Store,
) -> None:
  if not store.is_active:
    raise StoreInactiveError(store.id)


async def get_used_capacity(
  db: AsyncSession,
  store_id: int,
) -> int:
  statement = select(
    func.coalesce(
      func.sum(Inventory.quantity),
      0,
    )
  ).where(
    Inventory.store_id == store_id,
  )

  result = await db.scalar(statement)

  return int(result or 0)


async def get_inventory_for_update(
  db: AsyncSession,
  store_id: int,
  product_ids: list[int],
) -> dict[int, Inventory]:
  statement = (
    select(Inventory)
    .where(
      Inventory.store_id == store_id,
      Inventory.product_id.in_(product_ids),
    )
    .options(
      joinedload(Inventory.product),
    )
    .order_by(Inventory.product_id)
    .with_for_update(of=Inventory)
    .execution_options(populate_existing=True)
  )

  result = await db.scalars(statement)

  return {item.product_id: item for item in result}


async def get_operation_by_request_id(
  db: AsyncSession,
  store_id: int,
  request_id: UUID,
) -> Operation | None:
  statement = (
    select(Operation)
    .where(
      Operation.store_id == store_id,
      Operation.request_id == request_id,
    )
    .options(
      selectinload(Operation.items),
    )
  )

  return await db.scalar(statement)


def validate_balance(
  available: int,
  required: int,
) -> None:
  if available < required:
    raise InsufficientBalanceError(
      available=available,
      required=required,
    )


def validate_capacity(
  available: int,
  required: int,
) -> None:
  if available < required:
    raise InsufficientCapacityError(
      available=available,
      required=required,
    )
