from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...enums import StoreStage
from ...models import (
  AutomationLog,
  AutomationRule,
  Inventory,
)
from ...schemas.automation import (
  AutomationOut,
  LogOut,
  LogsOut,
  RuleOut,
  RulePut,
  RuleRow,
)
from ..game import get_active_game
from .exceptions import (
  AutomationError,
  ProductUnavailableError,
)
from .helpers import (
  get_inventory_for_update,
  get_store_model,
  validate_store_active,
)


async def get_automation(
  db: AsyncSession,
  game_id: int,
  store_id: int,
) -> AutomationOut:
  await get_active_game(
    db,
    game_id,
  )

  store = await get_store_model(
    db,
    game_id,
    store_id,
  )

  validate_store_active(store)

  statement = (
    select(
      AutomationRule,
      Inventory.product_id,
      Inventory.quantity,
    )
    .join(
      Inventory,
      Inventory.id == AutomationRule.inventory_id,
    )
    .where(
      Inventory.store_id == store.id,
    )
    .order_by(
      Inventory.product_id,
    )
  )

  result = await db.execute(statement)

  return AutomationOut(
    store_id=store.id,
    unlocked=store.stage == StoreStage.STORE,
    rules=[
      RuleRow(
        product_id=product_id,
        quantity=quantity,
        rule=RuleOut.model_validate(rule),
      )
      for rule, product_id, quantity in result
    ],
  )


async def put_rule(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  product_id: int,
  data: RulePut,
) -> RuleOut:
  game = await get_active_game(
    db,
    game_id,
    for_update=True,
  )

  store = await get_store_model(
    db,
    game.id,
    store_id,
    for_update=True,
  )

  validate_store_active(store)

  if data.is_enabled and store.stage != StoreStage.STORE:
    raise AutomationError("Для автоматической закупки улучшите ларёк до магазина")

  inventory = await get_inventory_for_update(
    db,
    store.id,
    [product_id],
  )

  position = inventory.get(product_id)

  if position is None:
    raise ProductUnavailableError(
      product_id,
    )

  if data.is_enabled and not position.product.is_active:
    raise ProductUnavailableError(
      product_id,
    )

  if data.is_enabled and data.min_quantity >= store.capacity:
    raise AutomationError("Порог остатка должен быть меньше вместимости склада")

  if data.is_enabled and data.order_quantity > store.capacity:
    raise AutomationError("Размер закупаемой партии превышает вместимость склада")

  statement = (
    select(AutomationRule)
    .where(
      AutomationRule.inventory_id == position.id,
    )
    .with_for_update()
  )

  rule = await db.scalar(statement)

  if rule is None:
    rule = AutomationRule(
      inventory_id=position.id,
    )

    db.add(rule)

  rule.min_quantity = data.min_quantity

  rule.order_quantity = data.order_quantity

  rule.is_enabled = data.is_enabled

  game.updated_at = func.now()

  await db.flush()

  return RuleOut.model_validate(rule)


async def get_logs(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  limit: int,
  cursor: int | None,
) -> LogsOut:
  await get_store_model(
    db,
    game_id,
    store_id,
  )

  statement = (
    select(AutomationLog)
    .join(
      AutomationLog.rule,
    )
    .join(
      AutomationRule.inventory,
    )
    .where(
      Inventory.store_id == store_id,
    )
  )

  if cursor is not None:
    statement = statement.where(
      AutomationLog.id < cursor,
    )

  statement = statement.order_by(
    AutomationLog.id.desc(),
  ).limit(limit + 1)

  result = await db.scalars(statement)

  rows = result.all()

  visible = rows[:limit]

  next_cursor = None

  if len(rows) > limit:
    next_cursor = visible[-1].id

  return LogsOut(
    logs=[LogOut.model_validate(row) for row in visible],
    next_cursor=next_cursor,
  )
