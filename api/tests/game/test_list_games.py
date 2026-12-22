from datetime import UTC, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import Game


async def test_list_games_empty(
  client: AsyncClient,
):
  response = await client.get("/game")

  assert response.status_code == 200
  assert response.json() == []


async def test_list_games(
  client: AsyncClient,
  created_game: dict,
):
  response = await client.get("/game")

  assert response.status_code == 200

  games = response.json()

  assert len(games) == 1
  assert games[0]["id"] == created_game["id"]
  assert games[0]["name"] == created_game["name"]

  assert "stores" not in games[0]
  assert "seed" not in games[0]


async def test_list_games_default_filter(
  client: AsyncClient,
  archived_game: dict,
):
  response = await client.get("/game")

  assert response.status_code == 200
  assert response.json() == []


async def test_list_games_filters(
  client: AsyncClient,
  archived_game: dict,
):
  response = await client.post(
    "/game",
    json={
      "game_name": "Вторая игра",
      "store_name": "Второй магазин",
    },
  )

  assert response.status_code == 201

  active_game = response.json()

  active_response = await client.get(
    "/game",
    params={"state": "active"},
  )

  archived_response = await client.get(
    "/game",
    params={"state": "archived"},
  )

  all_response = await client.get(
    "/game",
    params={"state": "all"},
  )

  assert active_response.status_code == 200
  assert archived_response.status_code == 200
  assert all_response.status_code == 200

  assert [game["id"] for game in active_response.json()] == [active_game["id"]]

  assert [game["id"] for game in archived_response.json()] == [archived_game["id"]]

  assert {game["id"] for game in all_response.json()} == {
    active_game["id"],
    archived_game["id"],
  }


async def test_list_games_order_by_updated_at(
  client: AsyncClient,
  sessions: async_sessionmaker[AsyncSession],
  created_game: dict,
):
  response = await client.post(
    "/game",
    json={
      "game_name": "Вторая игра",
      "store_name": "Второй магазин",
    },
  )

  assert response.status_code == 201

  second_game = response.json()

  async with sessions.begin() as session:
    await session.execute(
      update(Game)
      .where(Game.id == second_game["id"])
      .values(
        updated_at=datetime(
          2020,
          1,
          1,
          tzinfo=UTC,
        ),
      )
    )

  response = await client.get("/game")

  assert response.status_code == 200

  games = response.json()

  assert [game["id"] for game in games] == [
    created_game["id"],
    second_game["id"],
  ]


@pytest.mark.parametrize(
  "state",
  [
    "unknown",
    "deleted",
    "123",
    "",
  ],
)
async def test_list_games_invalid_filter(
  client: AsyncClient,
  state: str,
):
  response = await client.get(
    "/game",
    params={"state": state},
  )

  assert response.status_code == 422
