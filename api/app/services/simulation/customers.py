from random import Random

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager, joinedload

from ...enums import StoreStage
from ...models import (
  Game,
  Inventory,
  Product,
  Store,
)
from ...schemas.customer import CustomersPreviewOut
from ..game import get_active_game
from ..store.helpers import (
  get_store_model,
  validate_store_active,
)
from .baskets import build_customer
from .demand import demand_weight


def generate_customers_count(
  rng: Random,
  game: Game,
) -> int:
  return rng.randint(
    game.min_customers,
    game.max_customers,
  )


def generate_customers(
  game: Game,
  store: Store,
  positions: list[Inventory],
) -> CustomersPreviewOut:
  seed = f"{game.seed}:{store.id}:{game.current_day}"

  rng = Random(f"{seed}:count")

  customers_count = generate_customers_count(
    rng,
    game,
  )

  stock = {position.product_id: position.quantity for position in positions}

  offers: list[tuple[Inventory, float]] = []

  for position in positions:
    weight = demand_weight(position)

    if weight > 0:
      offers.append(
        (position, weight),
      )

  customers = [
    build_customer(
      rng=Random(f"{seed}:customer:{number}"),
      number=number,
      stage=store.stage,
      offers=offers,
      stock=stock,
    )
    for number in range(1, customers_count + 1)
  ]

  return CustomersPreviewOut(
    store_id=store.id,
    game_day=game.current_day,
    customers=customers,
  )


async def get_customer_inventory(
  db: AsyncSession,
  store: Store,
  *,
  for_update: bool = False,
) -> list[Inventory]:
  statement = (
    select(Inventory)
    .join(Inventory.product)
    .options(
      contains_eager(
        Inventory.product,
      ),
      joinedload(
        Inventory.demand_profile,
      ),
    )
    .where(
      Inventory.store_id == store.id,
      Product.is_active.is_(True),
    )
    .order_by(
      Product.sku,
    )
  )

  if store.stage == StoreStage.KIOSK:
    statement = statement.where(
      Product.required_stage == StoreStage.KIOSK,
    )

  if for_update:
    statement = (
      statement
      .with_for_update(
        of=Inventory,
      )
      .execution_options(
        populate_existing=True,
      )
    )

  result = await db.scalars(statement)

  return list(result)


async def preview_customers(
  db: AsyncSession,
  game_id: int,
  store_id: int,
) -> CustomersPreviewOut:
  game = await get_active_game(
    db,
    game_id,
  )

  store = await get_store_model(
    db,
    game.id,
    store_id,
  )

  validate_store_active(store)

  positions = await get_customer_inventory(
    db,
    store,
  )

  return generate_customers(
    game=game,
    store=store,
    positions=positions,
  )
