from typing import Literal

from pydantic import BaseModel, Field, computed_field

from ..enums import OperationType
from .operation import OperationCreate, OperationOut


class WithdrawalCreate(OperationCreate):
  amount: int = Field(
    gt=0,
    le=2**63 - 1,
    strict=True,
    description="Сумма вывода в копейках",
  )


class WithdrawalOut(
  OperationOut[Literal[OperationType.WITHDRAWAL]],
):
  @computed_field
  @property
  def withdrawn_amount(self) -> int:
    return -self.amount


class WithdrawalInfoOut(BaseModel):
  store_id: int

  balance: int

  minimum_balance: int

  rent_debt: int = Field(
    ge=0,
    description="Общая задолженность по аренде",
  )

  available_amount: int = Field(
    ge=0,
  )

  store_withdrawn: int

  player_withdrawn: int

  @computed_field
  @property
  def can_withdraw(self) -> bool:
    return self.available_amount > 0

  @computed_field
  @property
  def balance_after_rent(self) -> int:
    return self.balance - self.rent_debt

  @computed_field
  @property
  def has_rent_debt(self) -> bool:
    return self.rent_debt > 0
