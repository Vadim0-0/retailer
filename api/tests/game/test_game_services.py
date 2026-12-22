import pytest
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.models import (
  DemandProfile,
  Game,
  Inventory,
  Operation,
  Store,
)
from app.schemas.game import GameCreate
from app.services.game import (
  GameInactiveError,
  GameNotFoundError,
  create_game,
  get_active_game,
)


async def test_get_active_game(
  db: AsyncSession,
  created_game: dict,
):
  game = await get_active_game(
    db,
    created_game["id"],
  )

  assert game.id == created_game["id"]
  assert game.is_active is True


@pytest.mark.parametrize(
  "for_update",
  [True, False],
)
async def test_get_active_game_for_update(
  db: AsyncSession,
  test_engine: AsyncEngine,
  created_game: dict,
  for_update: bool,
):
  statements: list[str] = []

  def capture_sql(
    conn,
    cursor,
    statement,
    parameters,
    context,
    executemany,
  ):
    statements.append(statement)

  engine = test_engine.sync_engine

  event.listen(
    engine,
    "before_cursor_execute",
    capture_sql,
  )

  try:
    game = await get_active_game(
      db,
      created_game["id"],
      for_update=for_update,
    )

    assert game.id == created_game["id"]

    has_lock = any("FOR UPDATE" in sql.upper() for sql in statements)

    assert has_lock is for_update

  finally:
    event.remove(
      engine,
      "before_cursor_execute",
      capture_sql,
    )


async def test_get_inactive_game(
  db: AsyncSession,
  archived_game: dict,
):
  with pytest.raises(GameInactiveError) as error:
    await get_active_game(
      db,
      archived_game["id"],
    )

  assert error.value.game_id == archived_game["id"]


async def test_get_active_game_not_found(
  db: AsyncSession,
):
  with pytest.raises(GameNotFoundError) as error:
    await get_active_game(
      db,
      999,
    )

  assert error.value.game_id == 999


async def test_create_game_rollback(
  sessions: async_sessionmaker[AsyncSession],
  catalog: None,
  game_data: dict[str, str],
):
  with pytest.raises(RuntimeError, match="Forced rollback"):
    async with sessions.begin() as session:
      await create_game(
        session,
        GameCreate(**game_data),
      )

      raise RuntimeError("Forced rollback")

  async with sessions() as session:
    for model in (
      Game,
      Store,
      Inventory,
      DemandProfile,
      Operation,
    ):
      count = await session.scalar(
        select(func.count()).select_from(model),
      )

      assert count == 0
