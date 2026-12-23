from fastapi import APIRouter

from . import game, store

router = APIRouter()

router.include_router(game.router)
router.include_router(store.router)


__all__ = [
  "router",
]
