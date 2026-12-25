from fastapi import APIRouter, status

from ..dependencies import DB, GameId
from ..schemas.day import DayOut, RunDayIn
from ..services import simulation as simulation_service

router = APIRouter(
  prefix="/game/{game_id}",
  tags=["Simulation"],
)


@router.post(
  "/day",
  response_model=DayOut,
  status_code=status.HTTP_200_OK,
  summary="Run game day",
  description=(
    "Проведение текущего игрового дня для всех открытых магазинов. "
    "Генерируются покупатели и корзины, проводятся продажи, "
    "списываются товары, начисляется выручка, аренда и пени. "
    "После успешного завершения начинается следующий игровой день."
  ),
  responses={
    404: {
      "description": "Игра не найдена",
    },
    409: {
      "description": (
        "Игра находится в архиве, номер дня изменился, "
        "отсутствуют открытые магазины или обнаружено "
        "расхождение финансовых показателей"
      ),
    },
    422: {
      "description": "Некорректный номер игрового дня",
    },
  },
)
async def run_day(
  game_id: GameId,
  data: RunDayIn,
  db: DB,
) -> DayOut:
  async with db.begin():
    return await simulation_service.run_day(
      db=db,
      game_id=game_id,
      data=data,
    )
