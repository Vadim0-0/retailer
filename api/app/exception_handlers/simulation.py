from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from ..services.simulation import DayConflictError


def register_simulation_exception_handlers(
  app: FastAPI,
) -> None:

  @app.exception_handler(DayConflictError)
  async def day_conflict_handler(
    request: Request,
    exc: DayConflictError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "DAY_CONFLICT",
        "detail": str(exc),
        "current_day": exc.current_day,
      },
    )
