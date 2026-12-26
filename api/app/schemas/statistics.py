from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from .finance import FinancialPeriod


class StatisticsFilters(FinancialPeriod):
  limit: int = Field(default=30, ge=1, le=100)
  cursor: int | None = Field(
    default=None,
    ge=1,
    le=2**31 - 1,
    description="Загрузить дни до указанного дня, исключая его",
  )


class StoreTotals(BaseModel):
  model_config = ConfigDict(from_attributes=True)

  revenue: int
  expenses: int
  withdrawals: int
  customers_count: int
  missed_customers: int
  sales_count: int
  sold_items: int

  @computed_field
  @property
  def cash_result(self) -> int:
    return self.revenue - self.expenses

  @computed_field
  @property
  def average_check(self) -> Decimal | None:
    if not self.sales_count:
      return None
    return round(Decimal(self.revenue) / self.sales_count, 2)

  @computed_field
  @property
  def conversion_percent(self) -> Decimal | None:
    if not self.customers_count:
      return None
    buyers = self.customers_count - self.missed_customers
    return round(Decimal(buyers) * 100 / self.customers_count, 2)


class StoreDayStats(StoreTotals):
  game_day: int


class ProductTotals(BaseModel):
  model_config = ConfigDict(from_attributes=True)

  sold_quantity: int
  sales_count: int
  revenue: int
  purchased_quantity: int
  purchases_count: int
  purchase_cost: int
  requested_quantity: int
  lost_quantity: int
  stockout_count: int

  @computed_field
  @property
  def cash_result(self) -> int:
    return self.revenue - self.purchase_cost

  @computed_field
  @property
  def fulfillment_rate(self) -> Decimal | None:
    if not self.requested_quantity:
      return None
    return round(Decimal(self.sold_quantity) * 100 / self.requested_quantity, 2)

  @computed_field
  @property
  def average_sale_price(self) -> Decimal | None:
    if not self.sold_quantity:
      return None
    return round(Decimal(self.revenue) / self.sold_quantity, 2)

  @computed_field
  @property
  def average_purchase_price(self) -> Decimal | None:
    if not self.purchased_quantity:
      return None
    return round(Decimal(self.purchase_cost) / self.purchased_quantity, 2)


class ProductDayStats(ProductTotals):
  game_day: int
  opening_quantity: int
  closing_quantity: int


class StatisticsOut[T, D](BaseModel):
  store_id: int
  product_id: int | None
  days_count: int
  first_day: int | None
  last_day: int | None
  totals: T
  days: list[D]
  next_cursor: int | None


StoreStatisticsOut = StatisticsOut[StoreTotals, StoreDayStats]
ProductStatisticsOut = StatisticsOut[ProductTotals, ProductDayStats]
