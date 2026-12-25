from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from ...enums import OperationSource, OperationType
from ...models import (
  Inventory,
  Operation,
  OperationItem,
  Store,
)
from ...schemas.sale import SaleCreate, SaleOut
from ..game import get_active_game
from .exceptions import (
  InsufficientStockError,
  ProductUnavailableError,
)
from .helpers import (
  build_operation_item,
  get_inventory_for_update,
  get_operation_by_request_id,
  get_store_model,
  validate_product_operation_request,
  validate_store_active,
)


def validate_sale_products(
  inventory: dict[int, Inventory],
  data: SaleCreate,
) -> None:
  for item in data.items:
    position = inventory.get(item.product_id)

    if position is None:
      raise ProductUnavailableError(
        item.product_id,
      )

    if position.quantity < item.quantity:
      raise InsufficientStockError(
        product_id=item.product_id,
        available=position.quantity,
        required=item.quantity,
      )


def apply_sale(
  store: Store,
  game_day: int,
  inventory: dict[int, Inventory],
  data: SaleCreate,
  *,
  source: OperationSource,
) -> Operation:
  validate_sale_products(
    inventory,
    data,
  )

  operation_items: list[OperationItem] = []

  for item in data.items:
    position = inventory[item.product_id]

    operation_item = build_operation_item(
      inventory=position,
      quantity=item.quantity,
      operation_type=OperationType.SALE,
    )

    position.quantity = operation_item.quantity_after

    operation_items.append(
      operation_item,
    )

  total_revenue = sum(
    item.total_price
    for item in operation_items
  )

  balance_before = store.balance

  balance_after = balance_before + total_revenue

  store.balance = balance_after

  return Operation(
    store_id=store.id,
    request_id=data.request_id,
    game_day=game_day,
    type=OperationType.SALE,
    source=source,
    amount=total_revenue,
    balance_before=balance_before,
    balance_after=balance_after,
    description="Продажа товаров",
    items=operation_items,
  )


async def sell_products(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  data: SaleCreate,
  *,
  source: OperationSource = OperationSource.PLAYER,
) -> SaleOut:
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
    validate_product_operation_request(
      operation=existing_operation,
      data=data,
      operation_type=OperationType.SALE,
      source=source,
    )

    return SaleOut.model_validate(
      existing_operation,
    )

  validate_store_active(store)

  product_ids = [item.product_id for item in data.items]

  inventory = await get_inventory_for_update(
    db,
    store.id,
    product_ids,
  )

  operation = apply_sale(
    store=store,
    game_day=game.current_day,
    inventory=inventory,
    data=data,
    source=source,
  )

  game.updated_at = func.now()

  db.add(operation)

  await db.flush()

  return SaleOut.model_validate(operation)
