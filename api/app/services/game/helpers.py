from ...config import settings
from ...enums import OperationSource, OperationType, StoreStage
from ...models import (
  DemandProfile,
  Inventory,
  Operation,
  Product,
  Store,
)


def build_first_store(
  name: str,
  products: list[Product],
) -> Store:
  return Store(
    name=name,
    stage=StoreStage.KIOSK,
    balance=settings.game_starting_balance,
    reputation=settings.game_initial_reputation,
    capacity=settings.game_initial_capacity,
    opened_day=1,
    daily_rent=settings.game_kiosk_daily_rent,
    rent_penalty_bps=settings.game_kiosk_rent_penalty_bps,
    inventory_items=[
      Inventory(
        product=product,
        quantity=0,
        purchase_price=product.base_purchase_price,
        sale_price=product.base_sale_price,
        demand_profile=DemandProfile(),
      )
      for product in products
    ],
  )


def build_initial_balance(
  store: Store,
) -> Operation:
  return Operation(
    store=store,
    game_day=store.opened_day,
    type=OperationType.INITIAL_BALANCE,
    source=OperationSource.SYSTEM,
    amount=store.balance,
    balance_before=0,
    balance_after=store.balance,
    description="Стартовый капитал",
  )
