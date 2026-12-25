from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...config import settings
from ...enums import (
  OperationSource,
  OperationType,
  StoreStage,
)
from ...models import (
  BranchOpening,
  DemandProfile,
  Inventory,
  Operation,
  Product,
  Store,
)
from ...schemas.development import (
  DevelopmentCreate,
  DevelopmentInfo,
  DevelopmentOut,
)
from ..game import get_active_game
from ..game.helpers import build_initial_balance
from .exceptions import (
  DevelopmentError,
  OperationRequestConflictError,
)
from .helpers import (
  get_operation_by_request_id,
  get_store_model,
  validate_store_active,
)

KIOSK_REQUIRED_SALES = 30

BRANCH_REQUIRED_SALES = 100

DEVELOPMENT_RESERVE = 700_000

STORE_CAPACITY = 500

KIOSK_UPGRADE_COST = 800_000

BRANCH_OPENING_COST = 1_500_000

BRANCH_STARTING_BALANCE = 1_000_000


async def get_terms(
  db: AsyncSession,
  store: Store,
) -> DevelopmentInfo:
  last_development_id = (
    select(
      func.coalesce(
        func.max(Operation.id),
        0,
      )
    )
    .where(
      Operation.store_id == store.id,
      Operation.type == OperationType.UPGRADE,
    )
    .correlate(None)
    .scalar_subquery()
  )

  statement = select(
    func.count(Operation.id),
  ).where(
    Operation.store_id == store.id,
    Operation.id > last_development_id,
    Operation.type == OperationType.SALE,
    Operation.source == OperationSource.SIMULATION,
  )

  sales_count = await db.scalar(statement)

  kiosk = store.stage == StoreStage.KIOSK

  current_products = (
    select(
      func.count(Inventory.id),
    )
    .join(
      Product,
      Product.id == Inventory.product_id,
    )
    .where(
      Inventory.store_id == store.id,
      Product.is_active.is_(True),
    )
    .scalar_subquery()
  )

  target_products = (
    select(
      func.count(Product.id),
    )
    .where(
      Product.is_active.is_(True),
      Product.required_stage.in_(
        [
          StoreStage.KIOSK,
          StoreStage.STORE,
        ]
      ),
    )
    .scalar_subquery()
  )

  result = await db.execute(
    select(
      current_products,
      target_products,
    )
  )

  current_count, target_count = result.one()

  return DevelopmentInfo(
    store_id=store.id,
    action=("upgrade" if kiosk else "open_branch"),
    sales_count=sales_count or 0,
    required_sales=(KIOSK_REQUIRED_SALES if kiosk else BRANCH_REQUIRED_SALES),
    balance=store.balance,
    rent_debt=store.rent_debt,
    fee=(KIOSK_UPGRADE_COST if kiosk else BRANCH_OPENING_COST),
    capital=(0 if kiosk else BRANCH_STARTING_BALANCE),
    reserve=DEVELOPMENT_RESERVE,
    target_capacity=(
      max(
        STORE_CAPACITY,
        store.capacity,
      )
      if kiosk
      else STORE_CAPACITY
    ),
    target_daily_rent=settings.game_store_daily_rent,
    current_capacity=store.capacity,
    current_daily_rent=store.daily_rent,
    current_products_count=current_count,
    target_products_count=target_count,
  )


async def get_development(
  db: AsyncSession,
  game_id: int,
  store_id: int,
) -> DevelopmentInfo:
  await get_active_game(
    db,
    game_id,
  )

  store = await get_store_model(
    db,
    game_id,
    store_id,
  )

  validate_store_active(store)

  return await get_terms(
    db,
    store,
  )


async def fill_catalog(
  db: AsyncSession,
  store: Store,
) -> None:
  existing_products = select(
    Inventory.product_id,
  ).where(
    Inventory.store_id == store.id,
  )

  statement = (
    select(Product)
    .where(
      Product.is_active.is_(True),
      Product.required_stage.in_(
        [
          StoreStage.KIOSK,
          StoreStage.STORE,
        ]
      ),
      Product.id.not_in(
        existing_products,
      ),
    )
    .order_by(
      Product.id,
    )
  )

  products = await db.scalars(statement)

  for product in products:
    position = Inventory(
      store_id=store.id,
      product_id=product.id,
      quantity=0,
      purchase_price=product.base_purchase_price,
      sale_price=product.base_sale_price,
      demand_profile=DemandProfile(),
    )

    db.add(position)


def build_development_result(
  operation: Operation,
  initial_operation: Operation | None,
) -> DevelopmentOut:
  capital = initial_operation.amount if initial_operation is not None else 0

  return DevelopmentOut(
    operation_id=operation.id,
    store_id=operation.store_id,
    game_day=operation.game_day,
    action=("open_branch" if initial_operation is not None else "upgrade"),
    branch_store_id=(initial_operation.store_id if initial_operation is not None else None),
    fee=-operation.amount - capital,
    capital=capital,
    balance_after=operation.balance_after,
  )


async def develop_store(
  db: AsyncSession,
  game_id: int,
  store_id: int,
  data: DevelopmentCreate,
) -> DevelopmentOut:
  game = await get_active_game(
    db,
    game_id,
    for_update=True,
  )

  store = await get_store_model(
    db,
    game_id,
    store_id,
    for_update=True,
  )

  existing_operation = await get_operation_by_request_id(
    db,
    store.id,
    data.request_id,
  )

  if existing_operation is not None:
    opening = await db.get(
      BranchOpening,
      existing_operation.id,
    )

    if (
      existing_operation.type != OperationType.UPGRADE
      or existing_operation.source != OperationSource.PLAYER
      or (opening is not None) != (data.action == "open_branch")
      or (opening is not None and opening.branch_name != data.branch_name)
    ):
      raise OperationRequestConflictError(
        data.request_id,
      )

    initial_operation = None

    if opening is not None:
      result = await db.scalars(
        select(Operation).where(
          Operation.id == opening.initial_operation_id,
        )
      )

      initial_operation = result.one()

    return build_development_result(
      existing_operation,
      initial_operation,
    )

  validate_store_active(store)

  terms = await get_terms(
    db,
    store,
  )

  if data.action != terms.action:
    raise DevelopmentError("Действие недоступно на текущем этапе развития")

  if not terms.available:
    raise DevelopmentError(
      "Не выполнены условия развития магазина",
      missing_sales=terms.missing_sales,
      missing_money=terms.missing_money,
    )

  balance_before = store.balance

  store.balance -= terms.total_cost

  operation = Operation(
    store_id=store.id,
    request_id=data.request_id,
    game_day=game.current_day,
    type=OperationType.UPGRADE,
    source=OperationSource.PLAYER,
    amount=-terms.total_cost,
    balance_before=balance_before,
    balance_after=store.balance,
    description=(
      "Улучшение ларька до магазина"
      if data.action == "upgrade"
      else f"Открытие филиала «{data.branch_name}»"
    ),
    items=[],
  )

  db.add(operation)

  game.updated_at = func.now()

  initial_operation = None

  if data.action == "upgrade":
    store.stage = StoreStage.STORE

    store.capacity = terms.target_capacity

    store.daily_rent = terms.target_daily_rent

    target_store = store

  else:
    if not data.branch_name:
      raise DevelopmentError("Необходимо указать название филиала")

    target_store = Store(
      game_id=game.id,
      name=data.branch_name,
      stage=StoreStage.STORE,
      balance=terms.capital,
      capacity=terms.target_capacity,
      reputation=settings.game_initial_reputation,
      opened_day=game.current_day,
      daily_rent=terms.target_daily_rent,
      rent_penalty_bps=store.rent_penalty_bps,
    )

    initial_operation = build_initial_balance(
      target_store,
    )

    db.add_all(
      [
        target_store,
        initial_operation,
      ]
    )

  await db.flush()

  if initial_operation is not None:
    db.add(
      BranchOpening(
        operation_id=operation.id,
        initial_operation_id=initial_operation.id,
        branch_name=target_store.name,
      )
    )

  await fill_catalog(
    db,
    target_store,
  )

  await db.flush()

  return build_development_result(
    operation,
    initial_operation,
  )
