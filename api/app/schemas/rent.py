from datetime import datetime
from typing import Literal

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  computed_field,
)

from ..enums import OperationType
from .operation import OperationCreate, OperationOut


class RentPaymentCreate(OperationCreate):
  amount: int = Field(
    gt=0,
    le=2**63 - 1,
    strict=True,
    description="Сумма погашения аренды в копейках",
  )


class RentPaymentOut(
  OperationOut[Literal[OperationType.RENT]],
):
  rent_penalty_paid: int

  @computed_field
  @property
  def paid_amount(self) -> int:
    return -self.amount

  @computed_field
  @property
  def principal_paid(self) -> int:
    return self.paid_amount - self.rent_penalty_paid


class RentInfoOut(BaseModel):
  store_id: int

  balance: int

  daily_rent: int

  rent_principal: int

  rent_penalty: int

  rent_penalty_bps: int

  game_is_active: bool

  store_is_active: bool

  @computed_field
  @property
  def rent_debt(self) -> int:
    return self.rent_principal + self.rent_penalty

  @computed_field
  @property
  def available_payment(self) -> int:
    if not self.game_is_active or not self.store_is_active:
      return 0

    return min(
      self.balance,
      self.rent_debt,
    )


  @computed_field
  @property
  def can_pay(self) -> bool:
    return self.available_payment > 0


  @computed_field
  @property
  def can_pay_full(self) -> bool:
    return (
      self.rent_debt > 0
      and self.available_payment == self.rent_debt
    )


class RentAccrualOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  id: int

  store_id: int

  game_day: int

  rent_amount: int

  principal_before: int

  penalty_before: int

  rate_bps: int

  penalty_amount: int

  debt_before: int

  total_accrued: int

  debt_after: int

  created_at: datetime


class RentHistoryOut(BaseModel):
  accruals: list[RentAccrualOut]

  next_cursor: int | None