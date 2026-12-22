from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
  DemandProfile,
  Game,
  Inventory,
  Operation,
  Store,
)


async def test_archive_game(
  client: AsyncClient,
  created_game: dict,
):
  game_id = created_game["id"]

  response = await client.patch(
    f"/game/{game_id}/archive",
  )

  assert response.status_code == 200

  game = response.json()

  assert game["id"] == game_id
  assert game["is_active"] is False


async def test_archive_game_twice(
  client: AsyncClient,
  archived_game: dict,
):
  game_id = archived_game["id"]

  response = await client.patch(
    f"/game/{game_id}/archive",
  )

  assert response.status_code == 200
  assert response.json() == archived_game


async def test_archive_game_not_found(
  client: AsyncClient,
):
  response = await client.patch(
    "/game/999/archive",
  )

  assert response.status_code == 404
  assert response.json()["code"] == "GAME_NOT_FOUND"


async def test_archive_preserves_data(
  db: AsyncSession,
  created_game: dict,
  archived_game: dict,
):
  game_id = created_game["id"]

  store_data = created_game["stores"][0]

  game = await db.get(
    Game,
    game_id,
  )

  assert game is not None

  assert game.is_active is False

  assert game.current_day == created_game["current_day"]

  store = await db.get(
    Store,
    store_data["id"],
  )

  assert store is not None

  assert store.balance == store_data["balance"]

  assert store.reputation == store_data["reputation"]

  assert store.capacity == store_data["capacity"]

  assert store.game_id == game_id

  inventory = (await db.scalars(select(Inventory).where(Inventory.store_id == store.id))).one()

  assert inventory.quantity == 0

  profile = await db.scalar(
    select(DemandProfile).where(
      DemandProfile.inventory_id == inventory.id,
    )
  )

  assert profile is not None

  operation = (await db.scalars(select(Operation).where(Operation.store_id == store.id))).one()

  assert operation.balance_after == store.balance

  assert archived_game["id"] == created_game["id"]
  assert archived_game["is_active"] is False
