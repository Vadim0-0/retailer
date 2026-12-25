from fastapi import FastAPI

from .game import register_game_exception_handlers
from .simulation import register_simulation_exception_handlers
from .store import register_store_exception_handlers


def register_exception_handlers(
  app: FastAPI,
) -> None:
  register_game_exception_handlers(app)
  register_store_exception_handlers(app)
  register_simulation_exception_handlers(app)


__all__ = [
  "register_exception_handlers",
]
