from pydantic import BaseModel, ConfigDict, computed_field

from ..enums import StoreStage
from .inventory import InventoryOut


class StoreShortOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  id: int

  game_id: int

  name: str

  stage: StoreStage

  balance: int

  reputation: int

  capacity: int

  daily_rent: int

  opened_day: int

  is_active: bool

  rent_debt: int

  @computed_field
  @property
  def automation_unlocked(self) -> bool:
    return self.stage == StoreStage.STORE


class StoreOut(StoreShortOut):
  inventory_items: list[InventoryOut]

  @computed_field
  @property
  def used_capacity(self) -> int:
    return sum(item.quantity for item in self.inventory_items)

  @computed_field
  @property
  def free_capacity(self) -> int:
    return self.capacity - self.used_capacity

  @computed_field
  @property
  def capacity_percent(self) -> float:
    return round(
      self.used_capacity / self.capacity * 100,
      2,
    )

  @computed_field
  @property
  def products_count(self) -> int:
    return len(self.inventory_items)

  @computed_field
  @property
  def in_stock_count(self) -> int:
    return sum(1 for item in self.inventory_items if item.quantity > 0)

  @computed_field
  @property
  def out_of_stock_count(self) -> int:
    return self.products_count - self.in_stock_count

  @computed_field
  @property
  def inventory_replacement_value(self) -> int:
    return sum(item.quantity * item.purchase_price for item in self.inventory_items)

  @computed_field
  @property
  def inventory_sale_value(self) -> int:
    return sum(item.quantity * item.sale_price for item in self.inventory_items)

  @computed_field
  @property
  def potential_margin(self) -> int:
    return self.inventory_sale_value - self.inventory_replacement_value
