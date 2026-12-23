from ...models import Inventory


def demand_weight(
  position: Inventory,
) -> float:
  product = position.product
  profile = position.demand_profile

  multiplier = float(profile.multiplier) if profile is not None and profile.is_enabled else 1.0

  return float(product.base_demand) * multiplier


def calculate_purchase_probability(
  position: Inventory,
) -> float:
  base_price = position.product.base_sale_price
  current_price = position.sale_price

  return min(
    1.0,
    0.9 * (base_price / current_price) ** 2,
  )
