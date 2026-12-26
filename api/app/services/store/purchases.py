from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from ...enums import OperationSource, OperationType, StoreStage
from ...models import Inventory, Operation, OperationItem, Store
from ...schemas.purchase import PurchaseCreate, PurchaseOut
from ..game import get_active_game
from .exceptions import (
  ProductUnavailableError,
)
from .helpers import (
  build_operation_item,
  get_inventory_for_update,
  get_operation_by_request_id,
  get_store_model,
  get_used_capacity,
  validate_balance,
  validate_capacity,
  validate_product_operation_request,
  validate_store_active,
)


def validate_purchase_products(
  store: Store,
  inventory: dict[int, Inventory],
  data: PurchaseCreate,
) -> None:
  for item in data.items:
    position = inventory.get(item.product_id)

    if position is None:
      raise ProductUnavailableError(
        item.product_id,
      )

    product = position.product

    if not product.is_active:
      raise ProductUnavailableError(
        item.product_id,
      )

    if store.stage == StoreStage.KIOSK and product.required_stage == StoreStage.STORE:
      raise ProductUnavailableError(
        item.product_id,
      )


def apply_purchase(
  store: Store,
  game_day: int,
  inventory: dict[int, Inventory],
  data: PurchaseCreate,
  *,
  source: OperationSource,
  free_capacity: int,
  reserve: int = 0,
) -> Operation:
  validate_purchase_products(
    store,
    inventory,
    data,
  )

  total_quantity = sum(item.quantity for item in data.items)

  total_cost = sum(inventory[item.product_id].purchase_price * item.quantity for item in data.items)

  validate_capacity(
    available=free_capacity,
    required=total_quantity,
  )

  validate_balance(
    available=max(
      0,
      store.balance - reserve,
    ),
    required=total_cost,
  )

  operation_items: list[OperationItem] = []

  for item in data.items:
    position = inventory[item.product_id]

    operation_item = build_operation_item(
      inventory=position,
      quantity=item.quantity,
      operation_type=OperationType.PURCHASE,
    )

    position.quantity = operation_item.quantity_after

    operation_items.append(
      operation_item,
    )

  balance_before = store.balance

  store.balance -= total_cost

  return Operation(
    store_id=store.id,
    request_id=data.request_id,
    game_day=game_day,
    type=OperationType.PURCHASE,
    source=source,
    amount=-total_cost,
    balance_before=balance_before,
    balance_after=store.balance,
    description="Закупка товаров",
    items=operation_items,
  )


async def purchase_products(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  data: PurchaseCreate,
  *,
  source: OperationSource = OperationSource.PLAYER,
) -> PurchaseOut:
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
      operation_type=OperationType.PURCHASE,
      source=source,
    )

    return PurchaseOut.model_validate(
      existing_operation,
    )

  validate_store_active(store)

  product_ids = [item.product_id for item in data.items]

  inventory = await get_inventory_for_update(
    db,
    store.id,
    product_ids,
  )

  used_capacity = await get_used_capacity(
    db,
    store.id,
  )

  operation = apply_purchase(
    store=store,
    game_day=game.current_day,
    inventory=inventory,
    data=data,
    source=source,
    free_capacity=store.capacity - used_capacity,
  )

  game.updated_at = func.now()

  db.add(operation)

  await db.flush()

  return PurchaseOut.model_validate(operation)
