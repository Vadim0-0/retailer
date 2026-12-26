from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.enums import OperationSource, OperationType, StoreStage
from app.models import (
  DemandProfile,
  Game,
  Inventory,
  Operation,
  OperationItem,
  Product,
  Store,
)


async def test_create_game(
  created_game: dict,
  game_data: dict[str, str],
):
  assert created_game["id"] > 0
  assert created_game["name"] == game_data["game_name"]
  assert created_game["current_day"] == 1
  assert created_game["is_active"] is True

  assert created_game["min_customers"] == settings.game_min_customers
  assert created_game["max_customers"] == settings.game_max_customers

  assert created_game["stores_count"] == 1
  assert created_game["active_stores_count"] == 1
  assert created_game["is_network"] is False

  assert created_game["available_balance"] == settings.game_starting_balance
  assert created_game["total_capacity"] == settings.game_initial_capacity
  assert created_game["total_daily_rent"] == settings.game_kiosk_daily_rent


async def test_create_first_store(
  created_game: dict,
  game_data: dict[str, str],
):
  assert len(created_game["stores"]) == 1

  store = created_game["stores"][0]

  assert store["game_id"] == created_game["id"]
  assert store["name"] == game_data["store_name"]
  assert store["stage"] == StoreStage.KIOSK

  assert store["balance"] == settings.game_starting_balance
  assert store["capacity"] == settings.game_initial_capacity
  assert store["reputation"] == settings.game_initial_reputation

  assert store["daily_rent"] == settings.game_kiosk_daily_rent
  assert store["opened_day"] == 1
  assert store["is_active"] is True


async def test_create_initial_balance(
  db: AsyncSession,
  created_game: dict,
):
  store = created_game["stores"][0]

  result = await db.scalars(
    select(Operation).where(
      Operation.store_id == store["id"],
    ),
  )

  operation = result.one()

  assert operation.type == OperationType.INITIAL_BALANCE
  assert operation.source == OperationSource.SYSTEM

  assert operation.game_day == 1
  assert operation.amount == settings.game_starting_balance

  assert operation.balance_before == 0
  assert operation.balance_after == store["balance"]

  assert operation.request_id is not None

  assert operation.store_id == store["id"]

  assert operation.balance_before + operation.amount == operation.balance_after

  items_count = await db.scalar(
    select(func.count())
    .select_from(OperationItem)
    .where(OperationItem.operation_id == operation.id)
  )

  assert items_count == 0


async def test_create_inventory(
  db: AsyncSession,
  created_game: dict,
):
  store = created_game["stores"][0]

  result = await db.scalars(
    select(Inventory).where(
      Inventory.store_id == store["id"],
    ),
  )

  inventory = result.one()

  product = await db.scalar(
    select(Product).where(
      Product.sku == "DRK-001",
    ),
  )

  assert product is not None

  assert inventory.product_id == product.id
  assert inventory.quantity == 0

  assert inventory.purchase_price == product.base_purchase_price
  assert inventory.sale_price == product.base_sale_price


async def test_create_demand_profile(
  db: AsyncSession,
  created_game: dict,
):
  store = created_game["stores"][0]

  result = await db.scalars(
    select(DemandProfile).join(Inventory).where(Inventory.store_id == store["id"])
  )

  profile = result.one()

  assert profile.multiplier == Decimal("1.0000")

  assert profile.learning_rate == Decimal("0.1000")

  assert profile.history_days == 7

  assert profile.is_enabled is True

  assert profile.last_updated_day is None

  assert profile.reset_day is None


async def test_create_game_without_products(
  client: AsyncClient,
  db: AsyncSession,
  game_data: dict[str, str],
):
  response = await client.post(
    "/game",
    json=game_data,
  )

  assert response.status_code == 503
  assert response.json()["code"] == "EMPTY_KIOSK_CATALOG"

  for model in (
    Game,
    Store,
    Operation,
    OperationItem,
    Inventory,
    DemandProfile,
  ):
    count = await db.scalar(
      select(func.count()).select_from(model),
    )

    assert count == 0, f"Unexpected records in {model.__tablename__}"


async def test_create_game_with_multiple_products(
  client: AsyncClient,
  db: AsyncSession,
  extended_catalog: None,
  game_data: dict[str, str],
):
  response = await client.post(
    "/game",
    json=game_data,
  )

  assert response.status_code == 201

  store_id = response.json()["stores"][0]["id"]

  result = await db.scalars(
    select(Product.sku).join(Inventory).where(Inventory.store_id == store_id).order_by(Product.sku)
  )

  assert list(result) == [
    "BAK-001",
    "DRK-001",
    "DRY-001",
  ]

  profiles_count = await db.scalar(
    select(func.count())
    .select_from(DemandProfile)
    .join(Inventory)
    .where(Inventory.store_id == store_id)
  )

  assert profiles_count == 3


@pytest.mark.parametrize(
  "payload",
  [
    {},
    {
      "game_name": "Игра",
    },
    {
      "store_name": "Магазин",
    },
    {
      "game_name": "",
      "store_name": "Магазин",
    },
    {
      "game_name": "Игра",
      "store_name": "",
    },
    {
      "game_name": "   ",
      "store_name": "Магазин",
    },
    {
      "game_name": "Игра",
      "store_name": "   ",
    },
    {
      "game_name": "A" * 101,
      "store_name": "Магазин",
    },
    {
      "game_name": "Игра",
      "store_name": "A" * 101,
    },
    {
      "game_name": "Игра",
      "store_name": "Магазин",
      "balance": 999999999,
    },
    {
      "game_name": None,
      "store_name": "Магазин",
    },
  ],
)
async def test_create_game_invalid_data(
  client: AsyncClient,
  payload: dict,
):
  response = await client.post(
    "/game",
    json=payload,
  )

  assert response.status_code == 422


async def test_create_game_strip_whitespace(
  client: AsyncClient,
  catalog: None,
):
  response = await client.post(
    "/game",
    json={
      "game_name": "  Моя игра  ",
      "store_name": "  Мой магазин  ",
    },
  )

  assert response.status_code == 201

  game = response.json()

  assert game["name"] == "Моя игра"
  assert game["stores"][0]["name"] == "Мой магазин"
