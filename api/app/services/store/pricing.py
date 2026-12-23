from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import Inventory
from ...schemas.inventory import InventoryOut
from ...schemas.pricing import PricesOut, PricesUpdate
from ..game import get_active_game
from .exceptions import (
  ProductUnavailableError,
  SalePriceConflictError,
  SalePriceLimitError,
)
from .helpers import (
  get_inventory_for_update,
  get_store_model,
  validate_store_active,
)


async def update_prices(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  data: PricesUpdate,
) -> PricesOut:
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

  product_ids = [item.product_id for item in data.items]

  inventory = await get_inventory_for_update(
    db,
    store.id,
    product_ids,
  )

  changes: list[tuple[Inventory, int]] = []

  for item in data.items:
    position = inventory.get(item.product_id)

    if position is None:
      raise ProductUnavailableError(
        item.product_id,
      )

    if position.sale_price != item.expected_sale_price:
      raise SalePriceConflictError(
        product_id=item.product_id,
        expected=item.expected_sale_price,
        current=position.sale_price,
      )

    product = position.product

    price = product.base_sale_price if item.sale_price is None else item.sale_price

    if price > product.max_sale_price:
      raise SalePriceLimitError(
        product_id=item.product_id,
        requested=price,
        maximum=product.max_sale_price,
      )

    if price != position.sale_price:
      changes.append(
        (position, price),
      )

  if changes:
    for position, price in changes:
      position.sale_price = price

    game.updated_at = func.now()

    await db.flush()

  return PricesOut(
    store_id=store.id,
    changed_count=len(changes),
    items=[
      InventoryOut.model_validate(
        inventory[product_id],
      )
      for product_id in product_ids
    ],
  )
