import pytest
from httpx import AsyncClient


async def test_get_game(
  client: AsyncClient,
  created_game: dict,
):
  game_id = created_game["id"]

  response = await client.get(
    f"/game/{game_id}",
  )

  assert response.status_code == 200
  assert response.json() == created_game


async def test_get_archived_game(
  client: AsyncClient,
  archived_game: dict,
):
  game_id = archived_game["id"]

  response = await client.get(
    f"/game/{game_id}",
  )

  assert response.status_code == 200
  assert response.json()["is_active"] is False


async def test_get_game_not_found(
  client: AsyncClient,
):
  response = await client.get("/game/999")

  assert response.status_code == 404

  error = response.json()

  assert error["code"] == "GAME_NOT_FOUND"
  assert error["game_id"] == 999


@pytest.mark.parametrize(
  "game_id",
  [
    0,
    -1,
    -100,
    "abc",
    2**63,
  ],
)
async def test_get_game_invalid_id(
  client: AsyncClient,
  game_id: int | str,
):
  response = await client.get(
    f"/game/{game_id}",
  )

  assert response.status_code == 422
