import asyncio
import logging

from collections import Counter
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import AsyncSessionLocal, engine
from ..models import Product
from ..schemas.seed import SeedProduct, seed_product_adapter


logger = logging.getLogger(__name__)


SEED_DIR = Path(__file__).resolve().parents[1] / "seed"

PRODUCTS_FILE = SEED_DIR / "products.json"


def load_products() -> list[SeedProduct]:
  content = PRODUCTS_FILE.read_text(
    encoding="utf-8",
  )

  products = seed_product_adapter.validate_json(
    content,
  )

  sku_counts = Counter(
    product.sku
    for product in products
  )

  duplicates = [
    sku
    for sku, count in sku_counts.items()
    if count > 1
  ]

  if duplicates:
    raise ValueError(
      f"Duplicate product SKUs: {', '.join(duplicates)}"
    )

  return products


async def seed_products(
  db: AsyncSession,
  products: list[SeedProduct],
) -> list[str]:

  values = [
    product.model_dump()
    for product in products
  ]

  statement = (
    insert(Product)
    .values(values)
    .on_conflict_do_nothing(
      index_elements=[Product.sku],
    )
    .returning(Product.sku)
  )

  result = await db.execute(statement)

  return list(result.scalars().all())


async def main() -> None:
  try:
    logger.info("Starting database seed")

    products = load_products()

    logger.info(
      "Loaded %d products from JSON",
      len(products),
    )

    async with AsyncSessionLocal() as db:
      async with db.begin():
        created_skus = await seed_products(
          db,
          products,
        )

    created_count = len(created_skus)
    skipped_count = len(products) - created_count

    logger.info(
      "Created products: %d",
      created_count,
    )

    logger.info(
      "Skipped existing products: %d",
      skipped_count,
    )

    if created_skus:
      logger.info(
        "Created SKUs: %s",
        ", ".join(sorted(created_skus)),
      )

    logger.info("Database seed completed")

  finally:
    await engine.dispose()


if __name__ == "__main__":
  logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
  )

  asyncio.run(main())