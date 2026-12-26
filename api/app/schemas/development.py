from typing import Literal, Self

from pydantic import (
  BaseModel,
  Field,
  computed_field,
  model_validator,
)

from .operation import OperationCreate

DevelopmentAction = Literal[
  "upgrade",
  "open_branch",
]


class DevelopmentCreate(OperationCreate):
  action: DevelopmentAction

  branch_name: str | None = Field(
    default=None,
    max_length=100,
    pattern=r"^[^\x00]*$",
    description="Название нового магазина",
  )

  @model_validator(mode="after")
  def validate_branch_name(self) -> Self:
    if self.action == "open_branch":
      if not self.branch_name or not self.branch_name.strip():
        raise ValueError("Необходимо указать название нового магазина")

      self.branch_name = self.branch_name.strip()

    elif self.branch_name is not None:
      raise ValueError("Для улучшения ларька название не требуется")

    return self


class DevelopmentInfo(BaseModel):
  store_id: int

  action: DevelopmentAction

  sales_count: int

  required_sales: int

  balance: int

  rent_debt: int

  fee: int

  capital: int

  reserve: int

  target_capacity: int

  target_daily_rent: int

  current_capacity: int

  current_daily_rent: int

  current_products_count: int

  target_products_count: int

  @computed_field
  @property
  def total_cost(self) -> int:
    return self.fee + self.capital

  @computed_field
  @property
  def required_balance(self) -> int:
    return self.total_cost + self.reserve + self.rent_debt

  @computed_field
  @property
  def missing_sales(self) -> int:
    return max(
      0,
      self.required_sales - self.sales_count,
    )

  @computed_field
  @property
  def missing_money(self) -> int:
    return max(
      0,
      self.required_balance - self.balance,
    )

  @computed_field
  @property
  def available(self) -> bool:
    return self.missing_sales == 0 and self.missing_money == 0

  @computed_field
  @property
  def additional_products(self) -> int:
    if self.action == "open_branch":
      return self.target_products_count

    return max(
      0,
      self.target_products_count - self.current_products_count,
    )

  @computed_field
  @property
  def additional_capacity(self) -> int:
    if self.action == "open_branch":
      return self.target_capacity

    return self.target_capacity - self.current_capacity

  @computed_field
  @property
  def balance_after(self) -> int:
    return self.balance - self.total_cost

  @computed_field
  @property
  def unlocks_automation(self) -> bool:
    return self.action == "upgrade"


class DevelopmentOut(BaseModel):
  operation_id: int

  store_id: int

  game_day: int

  action: DevelopmentAction

  branch_store_id: int | None

  fee: int

  capital: int

  balance_after: int

  @computed_field
  @property
  def total_cost(self) -> int:
    return self.fee + self.capital
