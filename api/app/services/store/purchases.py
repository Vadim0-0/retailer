from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from ...enums import OperationSource, OperationType, StoreStage
from ...models import Inventory, Operation, OperationItem, Store
from ...schemas.purchase import PurchaseCreate, PurchaseOut
from ..game import get_active_game
from .exceptions import (
  OperationRequestConflictError,
  ProductUnavailableError,
)
from .helpers import (
  get_inventory_for_update,
  get_operation_by_request_id,
  get_store_model,
  get_used_capacity,
  validate_balance,
  validate_capacity,
  validate_store_active,
)


def validate_purchase_request(
  operation: Operation,
  data: PurchaseCreate,
  source: OperationSource,
) -> None:
  existing_items = {item.product_id: item.quantity for item in operation.items}

  requested_items = {item.product_id: item.quantity for item in data.items}

  if (
    operation.type != OperationType.PURCHASE
    or operation.source != source
    or existing_items != requested_items
  ):
    raise OperationRequestConflictError(
      data.request_id,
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
    validate_purchase_request(
      existing_operation,
      data,
      source,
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

  validate_purchase_products(
    store,
    inventory,
    data,
  )

  total_quantity = sum(item.quantity for item in data.items)

  total_cost = sum(inventory[item.product_id].purchase_price * item.quantity for item in data.items)

  used_capacity = await get_used_capacity(
    db,
    store.id,
  )

  free_capacity = store.capacity - used_capacity

  validate_capacity(
    available=free_capacity,
    required=total_quantity,
  )

  validate_balance(
    available=store.balance,
    required=total_cost,
  )

  balance_before = store.balance
  balance_after = balance_before - total_cost

  operation_items: list[OperationItem] = []

  for item in data.items:
    position = inventory[item.product_id]

    quantity_before = position.quantity
    quantity_after = quantity_before + item.quantity

    operation_items.append(
      OperationItem(
        product_id=position.product_id,
        quantity=item.quantity,
        unit_price=position.purchase_price,
        quantity_before=quantity_before,
        quantity_after=quantity_after,
      )
    )

    position.quantity = quantity_after

  operation = Operation(
    store_id=store.id,
    request_id=data.request_id,
    game_day=game.current_day,
    type=OperationType.PURCHASE,
    source=source,
    amount=-total_cost,
    balance_before=balance_before,
    balance_after=balance_after,
    description="Закупка товаров",
    items=operation_items,
  )

  store.balance = balance_after

  game.updated_at = func.now()

  db.add(operation)

  await db.flush()

  return PurchaseOut.model_validate(operation)
