from typing import Literal

from pydantic import BaseModel, computed_field


class RejectedItemOut(BaseModel):
  product_id: int

  name: str

  unit_price: int

  wanted_quantity: int

  reason: Literal[
    "price",
    "budget",
  ]


class BasketItemOut(BaseModel):
  product_id: int

  name: str

  unit_price: int

  requested_quantity: int

  quantity: int

  @computed_field
  @property
  def lost_quantity(self) -> int:
    return self.requested_quantity - self.quantity

  @computed_field
  @property
  def total_price(self) -> int:
    return self.unit_price * self.quantity


class CustomerOut(BaseModel):
  number: int

  budget: int

  rejected_items: list[RejectedItemOut]

  items: list[BasketItemOut]

  @computed_field
  @property
  def total(self) -> int:
    return sum(item.total_price for item in self.items)

  @computed_field
  @property
  def total_quantity(self) -> int:
    return sum(item.quantity for item in self.items)

  @computed_field
  @property
  def lost_quantity(self) -> int:
    return sum(item.lost_quantity for item in self.items)

  @computed_field
  @property
  def remaining_budget(self) -> int:
    return self.budget - self.total

  @computed_field
  @property
  def will_buy(self) -> bool:
    return self.total > 0

  @computed_field
  @property
  def rejected_by_price(self) -> int:
    return sum(item.reason == "price" for item in self.rejected_items)

  @computed_field
  @property
  def rejected_by_budget(self) -> int:
    return sum(item.reason == "budget" for item in self.rejected_items)


class CustomersPreviewOut(BaseModel):
  store_id: int

  game_day: int

  customers: list[CustomerOut]

  @computed_field
  @property
  def customers_count(self) -> int:
    return len(self.customers)

  @computed_field
  @property
  def buyers_count(self) -> int:
    return sum(customer.will_buy for customer in self.customers)

  @computed_field
  @property
  def missed_customers(self) -> int:
    return self.customers_count - self.buyers_count

  @computed_field
  @property
  def expected_revenue(self) -> int:
    return sum(customer.total for customer in self.customers)

  @computed_field
  @property
  def expected_sold_quantity(self) -> int:
    return sum(customer.total_quantity for customer in self.customers)

  @computed_field
  @property
  def lost_quantity(self) -> int:
    return sum(customer.lost_quantity for customer in self.customers)
