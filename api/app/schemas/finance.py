from typing import Self

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  computed_field,
  model_validator,
)


class FinancialPeriod(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
  )

  day_from: int = Field(
    default=1,
    ge=1,
    le=2**31 - 1,
    description="Начальный игровой день",
  )

  day_to: int | None = Field(
    default=None,
    ge=1,
    le=2**31 - 1,
    description="Конечный игровой день",
  )

  @model_validator(mode="after")
  def validate_period(self) -> Self:
    if self.day_to is not None and self.day_from > self.day_to:
      raise ValueError("Начальный игровой день не может быть больше конечного")

    return self


class FinancialReportOut(BaseModel):
  store_id: int

  day_from: int

  day_to: int

  operations_count: int

  opening_balance: int

  initial_capital: int

  revenue: int

  purchases: int

  rent: int

  rent_accrued: int

  penalty_accrued: int

  delivery: int

  upgrades: int

  withdrawals: int

  recorded_closing_balance: int

  transfers_in: int

  transfers_out: int

  @computed_field
  @property
  def total_rent_accrued(self) -> int:
    return self.rent_accrued + self.penalty_accrued

  @computed_field
  @property
  def expenses(self) -> int:
    return self.purchases + self.rent + self.delivery + self.upgrades

  @computed_field
  @property
  def cash_result(self) -> int:
    return self.revenue - self.expenses

  @computed_field
  @property
  def closing_balance(self) -> int:
    return (
      self.opening_balance
      + self.initial_capital
      + self.cash_result
      + self.transfers_in
      - self.transfers_out
      - self.withdrawals
    )

  @computed_field
  @property
  def difference(self) -> int:
    return self.recorded_closing_balance - self.closing_balance


class ReconciliationOut(BaseModel):
  store_id: int

  store_balance: int

  ledger_balance: int

  operations_count: int

  initial_count: int

  chain_errors: int

  item_errors: int

  example_error_id: int | None

  rent_principal: int

  rent_penalty: int

  ledger_principal: int

  ledger_penalty: int

  @computed_field
  @property
  def rent_principal_difference(self) -> int:
    return self.rent_principal - self.ledger_principal

  @computed_field
  @property
  def rent_penalty_difference(self) -> int:
    return self.rent_penalty - self.ledger_penalty

  @computed_field
  @property
  def difference(self) -> int:
    return self.store_balance - self.ledger_balance

  @computed_field
  @property
  def is_consistent(self) -> bool:
    return (
      self.initial_count == 1
      and self.chain_errors == 0
      and self.item_errors == 0
      and self.difference == 0
      and self.rent_principal_difference == 0
      and self.rent_penalty_difference == 0
    )
