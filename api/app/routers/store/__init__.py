from fastapi import APIRouter

from . import (
  automation,
  customers,
  details,
  development,
  finance,
  inventory,
  operations,
  rent,
  trade,
  withdrawals,
)

router = APIRouter(
  prefix="/game/{game_id}/store",
)

router.include_router(
  details.router,
  tags=["Store"],
)

router.include_router(
  inventory.router,
  tags=["Store - Inventory"],
)

router.include_router(
  trade.router,
  tags=["Store - Trade"],
)

router.include_router(
  withdrawals.router,
  tags=["Store - Withdrawals"],
)

router.include_router(
  operations.router,
  tags=["Store - Operations"],
)

router.include_router(
  finance.router,
  tags=["Store - Finance"],
)

router.include_router(
  customers.router,
  tags=["Store - Customers"],
)

router.include_router(
  rent.router,
  tags=["Store - Rent"],
)

router.include_router(
  development.router,
  tags=["Store - Development"],
)

router.include_router(
  automation.router,
  tags=["Store - Automation"],
)


__all__ = [
  "router",
]
