from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  computed_field,
)

from .automation import LogOut
from .finance import FinancialReportOut


class RunDayIn(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
  )

  expected_day: int = Field(
    ge=1,
    le=2**31 - 2,
    strict=True,
    description="Игровой день, который необходимо провести",
  )


class StoreDayOut(BaseModel):
  store_id: int

  customers_count: int

  sales_count: int

  missed_customers: int

  sold_quantity: int

  lost_quantity: int

  simulation_revenue: int

  rent_accrued: int

  penalty_accrued: int

  rent_paid: int

  rent_debt_before: int

  rent_debt_after: int

  balance_before_run: int

  balance_after_run: int

  finance: FinancialReportOut

  automation_logs: list[LogOut] = Field(
    default_factory=list,
  )

  @computed_field
  @property
  def automation_success_count(self) -> int:
    return sum(log.status == "success" for log in self.automation_logs)

  @computed_field
  @property
  def automation_skipped_count(self) -> int:
    return sum(log.status == "skipped" for log in self.automation_logs)

  @computed_field
  @property
  def automation_expenses(self) -> int:
    return sum(
      log.snapshot.get("spent", 0) for log in self.automation_logs if log.status == "success"
    )


class DayOut(BaseModel):
  game_id: int

  completed_day: int

  current_day: int

  stores: list[StoreDayOut]

  @computed_field
  @property
  def stores_count(self) -> int:
    return len(self.stores)

  @computed_field
  @property
  def total_customers(self) -> int:
    return sum(store.customers_count for store in self.stores)

  @computed_field
  @property
  def total_simulation_sales(self) -> int:
    return sum(store.sales_count for store in self.stores)

  @computed_field
  @property
  def total_missed_customers(self) -> int:
    return sum(store.missed_customers for store in self.stores)

  @computed_field
  @property
  def total_simulation_sold_quantity(self) -> int:
    return sum(store.sold_quantity for store in self.stores)

  @computed_field
  @property
  def total_revenue(self) -> int:
    return sum(store.finance.revenue for store in self.stores)

  @computed_field
  @property
  def total_simulation_revenue(self) -> int:
    return sum(store.simulation_revenue for store in self.stores)

  @computed_field
  @property
  def total_expenses(self) -> int:
    return sum(store.finance.expenses for store in self.stores)

  @computed_field
  @property
  def total_withdrawals(self) -> int:
    return sum(store.finance.withdrawals for store in self.stores)

  @computed_field
  @property
  def total_cash_result(self) -> int:
    return self.total_revenue - self.total_expenses

  @computed_field
  @property
  def total_balance(self) -> int:
    return sum(store.balance_after_run for store in self.stores)

  @computed_field
  @property
  def total_base_rent_accrued(self) -> int:
    return sum(store.rent_accrued for store in self.stores)

  @computed_field
  @property
  def total_rent_accrued(self) -> int:
    return self.total_base_rent_accrued + self.total_penalty_accrued

  @computed_field
  @property
  def total_penalty_accrued(self) -> int:
    return sum(store.penalty_accrued for store in self.stores)

  @computed_field
  @property
  def total_rent_paid(self) -> int:
    return sum(store.rent_paid for store in self.stores)

  @computed_field
  @property
  def total_rent_debt(self) -> int:
    return sum(store.rent_debt_after for store in self.stores)

  @computed_field
  @property
  def total_auto_purchases(self) -> int:
    return sum(store.automation_success_count for store in self.stores)

  @computed_field
  @property
  def total_automation_expenses(self) -> int:
    return sum(store.automation_expenses for store in self.stores)

  @computed_field
  @property
  def total_skipped_auto_purchases(self) -> int:
    return sum(store.automation_skipped_count for store in self.stores)
