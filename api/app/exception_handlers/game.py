from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from ..services.game import (
  EmptyKioskCatalogError,
  GameInactiveError,
  GameNotFoundError,
)


def register_game_exception_handlers(app: FastAPI) -> None:

  @app.exception_handler(GameNotFoundError)
  async def game_not_found_handler(
    request: Request,
    exc: GameNotFoundError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_404_NOT_FOUND,
      content={
        "code": "GAME_NOT_FOUND",
        "detail": str(exc),
        "game_id": exc.game_id,
      },
    )

  @app.exception_handler(GameInactiveError)
  async def game_inactive_handler(
    request: Request,
    exc: GameInactiveError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "GAME_INACTIVE",
        "detail": str(exc),
        "game_id": exc.game_id,
      },
    )

  @app.exception_handler(EmptyKioskCatalogError)
  async def empty_kiosk_catalog_handler(
    request: Request,
    exc: EmptyKioskCatalogError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
      content={
        "code": "EMPTY_KIOSK_CATALOG",
        "detail": str(exc),
      },
    )
