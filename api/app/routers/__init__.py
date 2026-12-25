from fastapi import APIRouter

from . import game, simulation, store

router = APIRouter()

router.include_router(game.router)
router.include_router(store.router)
router.include_router(simulation.router)


__all__ = [
  "router",
]
