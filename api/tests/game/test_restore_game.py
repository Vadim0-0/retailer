from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Inventory


async def test_restore_game(
  client: AsyncClient,
  archived_game: dict,
):
  game_id = archived_game["id"]

  response = await client.patch(
    f"/game/{game_id}/restore",
  )

  assert response.status_code == 200

  game = response.json()

  assert game["id"] == game_id
  assert game["is_active"] is True


async def test_restore_active_game(
  client: AsyncClient,
  created_game: dict,
):
  game_id = created_game["id"]

  response = await client.patch(
    f"/game/{game_id}/restore",
  )

  assert response.status_code == 200
  assert response.json()["is_active"] is True

  assert response.json()["updated_at"] == created_game["updated_at"]


async def test_restore_game_not_found(
  client: AsyncClient,
):
  response = await client.patch(
    "/game/999/restore",
  )

  assert response.status_code == 404
  assert response.json()["code"] == "GAME_NOT_FOUND"


async def test_restore_preserves_progress(
  client: AsyncClient,
  db: AsyncSession,
  progressed_game: dict,
):
  game_id = progressed_game["id"]
  store = progressed_game["stores"][0]

  archive = await client.patch(
    f"/game/{game_id}/archive",
  )

  assert archive.status_code == 200

  restore = await client.patch(
    f"/game/{game_id}/restore",
  )

  assert restore.status_code == 200

  response = await client.get(
    f"/game/{game_id}",
  )

  assert response.status_code == 200

  game = response.json()

  assert game["current_day"] == 15
  assert game["is_active"] is True

  assert game["stores"] == progressed_game["stores"]
  assert game["available_balance"] == progressed_game["available_balance"]

  quantity = await db.scalar(select(Inventory.quantity).where(Inventory.store_id == store["id"]))

  assert quantity == 25
