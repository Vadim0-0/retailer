import secrets

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...config import settings
from ...enums import StoreStage
from ...models import Game, Product
from ...schemas.game import GameCreate, GameOut, GameShortOut
from .exceptions import (
  EmptyKioskCatalogError,
  GameInactiveError,
  GameNotFoundError,
)
from .helpers import build_first_store, build_initial_balance


async def create_game(
  db: AsyncSession,
  data: GameCreate,
) -> GameOut:
  statement = (
    select(Product)
    .where(
      Product.is_active.is_(True),
      Product.required_stage == StoreStage.KIOSK,
    )
    .order_by(Product.sku)
  )

  result = await db.scalars(statement)

  products = list(result)

  if not products:
    raise EmptyKioskCatalogError()

  store = build_first_store(
    name=data.store_name,
    products=products,
  )

  game = Game(
    name=data.game_name,
    seed=secrets.randbits(63),
    current_day=1,
    min_customers=settings.game_min_customers,
    max_customers=settings.game_max_customers,
    stores=[store],
  )

  initial_balance = build_initial_balance(store)

  db.add_all(
    [
      game,
      initial_balance,
    ]
  )

  await db.flush()

  return GameOut.model_validate(game)


async def list_games(
  db: AsyncSession,
  *,
  is_active: bool | None = True,
) -> list[GameShortOut]:
  statement = select(Game).order_by(
    Game.updated_at.desc(),
    Game.id.desc(),
  )

  if is_active is not None:
    statement = statement.where(
      Game.is_active.is_(is_active),
    )

  result = await db.scalars(statement)

  return [GameShortOut.model_validate(game) for game in result]


async def get_game(
  db: AsyncSession,
  game_id: int,
) -> GameOut:
  statement = (
    select(Game)
    .where(Game.id == game_id)
    .options(
      selectinload(Game.stores),
    )
  )

  game = await db.scalar(statement)

  if game is None:
    raise GameNotFoundError(game_id)

  return GameOut.model_validate(game)


async def get_active_game(
  db: AsyncSession,
  game_id: int,
  *,
  for_update: bool = False,
) -> Game:
  statement = select(Game).where(
    Game.id == game_id,
  )

  if for_update:
    statement = statement.with_for_update()

  statement = statement.execution_options(
    populate_existing=True,
  )

  game = await db.scalar(statement)

  if game is None:
    raise GameNotFoundError(game_id)

  if not game.is_active:
    raise GameInactiveError(game_id)

  return game


async def set_game_active(
  db: AsyncSession,
  game_id: int,
  *,
  is_active: bool,
) -> GameShortOut:
  statement = (
    update(Game)
    .where(
      Game.id == game_id,
      Game.is_active.is_not(is_active),
    )
    .values(is_active=is_active)
    .returning(Game)
    .execution_options(populate_existing=True)
  )

  game = await db.scalar(statement)

  if game is None:
    game = await db.get(
      Game,
      game_id,
      populate_existing=True,
    )

  if game is None:
    raise GameNotFoundError(game_id)

  return GameShortOut.model_validate(game)


async def archive_game(
  db: AsyncSession,
  game_id: int,
) -> GameShortOut:
  return await set_game_active(
    db,
    game_id,
    is_active=False,
  )


async def restore_game(
  db: AsyncSession,
  game_id: int,
) -> GameShortOut:
  return await set_game_active(
    db,
    game_id,
    is_active=True,
  )
