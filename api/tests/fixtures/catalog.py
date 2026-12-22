import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import ProductCategory, StoreStage
from app.models import Product


@pytest.fixture
async def catalog(
  db: AsyncSession,
) -> None:
  products = [
    Product(
      sku="DRK-001",
      name="Вода",
      category=ProductCategory.DRINKS,
      base_purchase_price=2000,
      base_sale_price=4000,
      required_stage=StoreStage.KIOSK,
      is_active=True,
    ),
    Product(
      sku="DRK-002",
      name="Сок",
      category=ProductCategory.DRINKS,
      base_purchase_price=5000,
      base_sale_price=9000,
      required_stage=StoreStage.STORE,
      is_active=True,
    ),
    Product(
      sku="DRK-003",
      name="Лимонад",
      category=ProductCategory.DRINKS,
      base_purchase_price=3000,
      base_sale_price=6000,
      required_stage=StoreStage.KIOSK,
      is_active=False,
    ),
  ]

  async with db.begin():
    db.add_all(products)


@pytest.fixture
async def extended_catalog(
  db: AsyncSession,
  catalog: None,
) -> None:
  products = [
    Product(
      sku="BAK-001",
      name="Хлеб",
      category=ProductCategory.BAKERY,
      base_purchase_price=3000,
      base_sale_price=4500,
      required_stage=StoreStage.KIOSK,
      is_active=True,
    ),
    Product(
      sku="DRY-001",
      name="Молоко",
      category=ProductCategory.DAIRY,
      base_purchase_price=6500,
      base_sale_price=9000,
      required_stage=StoreStage.KIOSK,
      is_active=True,
    ),
  ]

  async with db.begin():
    db.add_all(products)
