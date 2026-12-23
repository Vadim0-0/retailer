from fastapi import APIRouter

from . import (
  customers,
  details,
  finance,
  inventory,
  operations,
  trade,
  withdrawals,
)

router = APIRouter(
  prefix="/game/{game_id}/store",
  tags=["Store"],
)

router.include_router(details.router)
router.include_router(inventory.router)
router.include_router(trade.router)
router.include_router(withdrawals.router)
router.include_router(operations.router)
router.include_router(finance.router)
router.include_router(customers.router)


__all__ = [
  "router",
]
