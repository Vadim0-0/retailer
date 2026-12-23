from random import Random
from uuid import UUID

from ...enums import StoreStage
from ...models import Inventory
from ...schemas.customer import (
  BasketItemOut,
  CustomerOut,
  RejectedItemOut,
)
from ...schemas.operation import OperationItemCreate
from ...schemas.sale import SaleCreate
from .demand import calculate_purchase_probability


def generate_budget(
  rng: Random,
  stage: str,
) -> int:
  if stage == StoreStage.KIOSK:
    return rng.randint(50, 350) * 100

  return rng.randint(150, 1000) * 100


def generate_basket_size(
  rng: Random,
  stage: str,
) -> int:
  if stage == StoreStage.KIOSK:
    return rng.randint(1, 3)

  return rng.randint(1, 6)


def generate_product_quantity(
  rng: Random,
) -> int:
  return rng.choices(
    population=[1, 2, 3],
    weights=[75, 20, 5],
    k=1,
  )[0]


def build_customer(
  rng: Random,
  number: int,
  stage: str,
  offers: list[tuple[Inventory, float]],
  stock: dict[int, int],
) -> CustomerOut:
  budget = generate_budget(
    rng,
    stage,
  )

  remaining_budget = budget

  basket_size = generate_basket_size(
    rng,
    stage,
  )

  pool = offers.copy()

  items: list[BasketItemOut] = []

  rejected_items: list[RejectedItemOut] = []

  for _ in range(min(basket_size, len(pool))):
    index = rng.choices(
      population=range(len(pool)),
      weights=[weight for _, weight in pool],
      k=1,
    )[0]

    position, _ = pool.pop(index)

    product = position.product

    price = position.sale_price

    wanted_quantity = generate_product_quantity(
      rng,
    )

    purchase_probability = calculate_purchase_probability(
      position,
    )

    if rng.random() >= purchase_probability:
      rejected_items.append(
        RejectedItemOut(
          product_id=position.product_id,
          name=product.name,
          unit_price=price,
          wanted_quantity=wanted_quantity,
          reason="price",
        )
      )

      continue

    affordable_quantity = remaining_budget // price

    requested_quantity = min(
      wanted_quantity,
      affordable_quantity,
    )

    if requested_quantity == 0:
      rejected_items.append(
        RejectedItemOut(
          product_id=position.product_id,
          name=product.name,
          unit_price=price,
          wanted_quantity=wanted_quantity,
          reason="budget",
        )
      )

      continue

    available_quantity = stock[position.product_id]

    quantity = min(
      requested_quantity,
      available_quantity,
    )

    stock[position.product_id] -= quantity

    remaining_budget -= quantity * price

    items.append(
      BasketItemOut(
        product_id=position.product_id,
        name=product.name,
        unit_price=price,
        requested_quantity=requested_quantity,
        quantity=quantity,
      )
    )

  return CustomerOut(
    number=number,
    budget=budget,
    items=items,
    rejected_items=rejected_items,
  )


def build_sale_request(
  customer: CustomerOut,
  request_id: UUID,
) -> SaleCreate | None:
  items = [
    OperationItemCreate(
      product_id=item.product_id,
      quantity=item.quantity,
    )
    for item in customer.items
    if item.quantity > 0
  ]

  if not items:
    return None

  return SaleCreate(
    request_id=request_id,
    items=items,
  )
