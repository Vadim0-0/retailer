from uuid import uuid7

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from ...enums import OperationSource, StoreStage
from ...models import (
  AutomationLog,
  AutomationRule,
  Inventory,
  Store,
)
from ...schemas.operation import OperationItemCreate
from ...schemas.purchase import PurchaseCreate
from ..store.exceptions import (
  InsufficientBalanceError,
  InsufficientCapacityError,
  ProductUnavailableError,
)
from ..store.helpers import get_used_capacity
from ..store.purchases import apply_purchase
from .demand import demand_weight


async def run_auto_purchases(
  db: AsyncSession,
  store: Store,
  day: int,
) -> list[AutomationLog]:
  if not store.is_active:
    return []

  if store.stage != StoreStage.STORE:
    return []

  statement = (
    select(
      AutomationRule,
      Inventory,
    )
    .join(
      Inventory,
      Inventory.id == AutomationRule.inventory_id,
    )
    .options(
      joinedload(
        Inventory.product,
      ),
      joinedload(
        Inventory.demand_profile,
      ),
    )
    .where(
      Inventory.store_id == store.id,
      AutomationRule.is_enabled.is_(True),
      Inventory.quantity <= AutomationRule.min_quantity,
      or_(
        AutomationRule.last_triggered_day.is_(None),
        AutomationRule.last_triggered_day < day,
      ),
    )
    .order_by(
      Inventory.quantity,
      AutomationRule.id,
    )
    .with_for_update(
      of=(Inventory, AutomationRule),
    )
    .execution_options(
      populate_existing=True,
    )
  )

  result = await db.execute(statement)

  rows = sorted(
    result.all(),
    key=lambda row: demand_weight(row[1]),
    reverse=True,
  )

  if not rows:
    return []

  used_capacity = await get_used_capacity(
    db,
    store.id,
  )

  free_capacity = store.capacity - used_capacity

  logs: list[AutomationLog] = []

  reserve = store.rent_debt + store.automation_minimum_balance

  for rank, (rule, position) in enumerate(
    rows,
    start=1,
  ):
    required_amount = position.purchase_price * rule.order_quantity

    available_amount = max(
      0,
      store.balance - reserve,
    )

    snapshot = {
      "product_id": position.product_id,
      "name": position.product.name,
      "unit_price": position.purchase_price,
      "min_quantity": rule.min_quantity,
      "order_quantity": rule.order_quantity,
      "purchase_rank": rank,
      "base_demand": float(
        position.product.base_demand,
      ),
      "demand_weight": demand_weight(position),
      "automation_minimum_balance": store.automation_minimum_balance,
      "rent_debt": store.rent_debt,
      "total_reserve": reserve,
      "required_amount": required_amount,
      "available_amount": available_amount,
      "missing_money": max(
        0,
        required_amount - available_amount,
      ),
      "free_capacity": free_capacity,
      "missing_capacity": max(
        0,
        rule.order_quantity - free_capacity,
      ),
      "quantity_before": position.quantity,
      "balance_before": store.balance,
    }

    data = PurchaseCreate(
      request_id=uuid7(),
      items=[
        OperationItemCreate(
          product_id=position.product_id,
          quantity=rule.order_quantity,
        )
      ],
    )

    operation = None

    status = "skipped"

    reason = None

    try:
      operation = apply_purchase(
        store=store,
        game_day=day,
        inventory={
          position.product_id: position,
        },
        data=data,
        source=OperationSource.AUTOMATION,
        free_capacity=free_capacity,
        reserve=reserve,
      )

    except InsufficientBalanceError:
      reason = "INSUFFICIENT_BALANCE"

      message = "Недостаточно денег с учётом резерва и задолженности по аренде"

    except InsufficientCapacityError as exc:
      reason = "INSUFFICIENT_CAPACITY"

      message = str(exc)

    except ProductUnavailableError as exc:
      reason = "PRODUCT_UNAVAILABLE"

      message = str(exc)

    else:
      db.add(operation)

      free_capacity -= rule.order_quantity

      status = "success"

      message = f"Автоматически закуплено {rule.order_quantity} шт."

    rule.last_triggered_day = day

    log = AutomationLog(
      rule_id=rule.id,
      game_day=day,
      operation=operation,
      status=status,
      message=message,
      snapshot={
        **snapshot,
        "reason": reason,
        "quantity_after": position.quantity,
        "balance_after": store.balance,
        "free_capacity_after": free_capacity,
        "spent": (-operation.amount if operation is not None else 0),
      },
    )

    db.add(log)

    logs.append(log)

  await db.flush()

  return logs
