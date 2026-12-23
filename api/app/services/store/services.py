from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager

from ...enums import ProductCategory
from ...models import Inventory, Product
from ...schemas.inventory import InventoryOut
from ...schemas.store import StoreOut
from .helpers import get_store_model


async def get_store(
  db: AsyncSession,
  game_id: int,
  store_id: int,
) -> StoreOut:
  store = await get_store_model(
    db,
    game_id,
    store_id,
    with_inventory=True,
  )

  response = StoreOut.model_validate(store)

  response.inventory_items.sort(
    key=lambda item: (
      item.product.name,
      item.id,
    ),
  )

  return response


async def get_inventory(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  *,
  search: str | None = None,
  category: ProductCategory | None = None,
  in_stock: bool | None = None,
  limit: int = 50,
  offset: int = 0,
) -> list[InventoryOut]:
  await get_store_model(
    db,
    game_id,
    store_id,
  )

  statement = (
    select(Inventory)
    .join(Inventory.product)
    .options(
      contains_eager(Inventory.product),
    )
    .where(
      Inventory.store_id == store_id,
    )
    .order_by(
      Product.name,
      Inventory.id,
    )
  )

  if search and search.strip():
    value = search.strip()

    statement = statement.where(
      or_(
        Product.name.icontains(
          value,
          autoescape=True,
        ),
        Product.sku.icontains(
          value,
          autoescape=True,
        ),
      )
    )

  if category is not None:
    statement = statement.where(
      Product.category == category,
    )

  if in_stock is True:
    statement = statement.where(
      Inventory.quantity > 0,
    )

  elif in_stock is False:
    statement = statement.where(
      Inventory.quantity == 0,
    )

  statement = statement.limit(limit).offset(offset)

  result = await db.scalars(statement)

  return [InventoryOut.model_validate(item) for item in result]
