from fastapi import APIRouter

from . import game


router = APIRouter()

router.include_router(game.router)


__all__ = [
  "router",
]