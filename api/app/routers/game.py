from typing import Annotated, Literal

from fastapi import APIRouter, Query, status

from ..dependencies import DB, GameId
from ..schemas.game import GameCreate, GameOut, GameShortOut
from ..services import game as game_service


router = APIRouter(
  prefix="/game",
  tags=["Game"],
)


GameState = Literal["active", "archived", "all"]


GAME_STATE_FILTERS: dict[GameState, bool | None] = {
  "active": True,
  "archived": False,
  "all": None,
}


@router.post(
  "",
  response_model=GameOut,
  status_code=status.HTTP_201_CREATED,
  summary="Create a new game",
  description="Создание игровой сессии и первого ларька.",
  responses={
    503: {
      "description": "Отсутствуют доступные товары для ларька",
    },
  },
)
async def create_game(
  data: GameCreate,
  db: DB,
) -> GameOut:
  async with db.begin():
    return await game_service.create_game(
      db,
      data,
    )


@router.get(
  "",
  response_model=list[GameShortOut],
  summary="Get games",
  description="Получение списка игровых сессий.",
)
async def list_games(
  db: DB,
  state: Annotated[
    GameState,
    Query(
      description="Фильтр игровых сессий",
    ),
  ] = "active",
) -> list[GameShortOut]:
  return await game_service.list_games(
    db,
    is_active=GAME_STATE_FILTERS[state],
  )


@router.get(
  "/{game_id}",
  response_model=GameOut,
  summary="Get game by ID",
  description="Получение состояния игры и её магазинов.",
  responses={
    404: {
      "description": "Игра не найдена",
    },
  },
)
async def get_game(
  game_id: GameId,
  db: DB,
) -> GameOut:
  return await game_service.get_game(
    db,
    game_id,
  )


@router.patch(
  "/{game_id}/archive",
  response_model=GameShortOut,
  summary="Archive game",
  description="Перемещение игровой сессии в архив.",
  responses={
    404: {
      "description": "Игра не найдена",
    },
  },
)
async def archive_game(
  game_id: GameId,
  db: DB,
) -> GameShortOut:
  async with db.begin():
    return await game_service.archive_game(
      db,
      game_id,
    )


@router.patch(
  "/{game_id}/restore",
  response_model=GameShortOut,
  summary="Restore game",
  description="Восстановление игровой сессии из архива.",
  responses={
    404: {
      "description": "Игра не найдена",
    },
  },
)
async def restore_game(
  game_id: GameId,
  db: DB,
) -> GameShortOut:
  async with db.begin():
    return await game_service.restore_game(
      db,
      game_id,
    )