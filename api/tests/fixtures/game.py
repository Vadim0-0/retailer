from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import Game, Inventory, Store


@pytest.fixture
def game_data() -> dict[str, str]:
  return {
    "game_name": "Тестовая игра",
    "store_name": "Тестовый ларёк",
  }


@pytest.fixture
async def created_game(
  client: AsyncClient,
  game_data: dict[str, str],
  catalog: None,
) -> dict[str, Any]:
  response = await client.post(
    "/game",
    json=game_data,
  )

  assert response.status_code == 201, response.text

  return response.json()


@pytest.fixture
async def archived_game(
  client: AsyncClient,
  created_game: dict[str, Any],
) -> dict[str, Any]:
  game_id = created_game["id"]

  response = await client.patch(
    f"/game/{game_id}/archive",
  )

  assert response.status_code == 200, response.text

  return response.json()


@pytest.fixture
async def progressed_game(
  created_game: dict[str, Any],
  sessions: async_sessionmaker[AsyncSession],
  client: AsyncClient,
) -> dict[str, Any]:
  game_id = created_game["id"]
  store_id = created_game["stores"][0]["id"]

  async with sessions.begin() as session:
    await session.execute(
      update(Game)
      .where(Game.id == game_id)
      .values(
        current_day=15,
      )
    )

    await session.execute(
      update(Store)
      .where(Store.id == store_id)
      .values(
        reputation=75,
        capacity=250,
      )
    )

    await session.execute(
      update(Inventory)
      .where(Inventory.store_id == store_id)
      .values(
        quantity=25,
      )
    )

  response = await client.get(
    f"/game/{game_id}",
  )

  assert response.status_code == 200, response.text

  return response.json()
