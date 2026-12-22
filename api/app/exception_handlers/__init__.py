from fastapi import FastAPI

from .game import register_game_exception_handlers


def register_exception_handlers(app: FastAPI) -> None:
  register_game_exception_handlers(app)


__all__ = [
  "register_exception_handlers",
]