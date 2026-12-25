from functools import cached_property
from typing import Self

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  computed_field,
  model_validator,
)

from ..enums import OperationSource, OperationType
from .operation import OperationItemOut, OperationOut


class OperationFilters(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
    str_strip_whitespace=True,
  )

  search: str | None = Field(
    default=None,
    max_length=150,
    pattern=r"^[^\x00]*$",
    description="Поиск по названию товара, SKU или описанию операции",
  )

  type: OperationType | None = Field(
    default=None,
    description="Тип операции",
  )

  source: OperationSource | None = Field(
    default=None,
    description="Источник операции",
  )

  product_id: int | None = Field(
    default=None,
    gt=0,
    le=2**63 - 1,
    description="Идентификатор товара",
  )

  operation_id: int | None = Field(
    default=None,
    gt=0,
    le=2**63 - 1,
    description="Идентификатор операции",
  )

  day_from: int | None = Field(
    default=None,
    gt=0,
    le=2**31 - 1,
    description="Начальный игровой день",
  )

  day_to: int | None = Field(
    default=None,
    gt=0,
    le=2**31 - 1,
    description="Конечный игровой день",
  )

  limit: int = Field(
    default=30,
    ge=1,
    le=100,
    description="Количество загружаемых операций",
  )

  cursor: str | None = Field(
    default=None,
    pattern=r"^[1-9][0-9]{0,9}:[1-9][0-9]{0,18}$",
    description="Курсор для загрузки следующих операций",
  )

  @cached_property
  def cursor_values(self) -> tuple[int, int] | None:
    if self.cursor is None:
      return None

    day, operation_id = self.cursor.split(":")

    return int(day), int(operation_id)

  @model_validator(mode="after")
  def validate_filters(self) -> Self:
    if self.day_from is not None and self.day_to is not None and self.day_from > self.day_to:
      raise ValueError("Начальный игровой день не может быть больше конечного")

    if self.cursor_values is not None:
      day, operation_id = self.cursor_values

      if day >= 2**31 or operation_id >= 2**63:
        raise ValueError("Некорректный курсор")

    return self


class HistoryProductOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  name: str

  sku: str


class HistoryItemOut(OperationItemOut):
  product: HistoryProductOut

  quantity_delta: int


class HistoryOperationOut(OperationOut):
  description: str | None

  items: list[HistoryItemOut]

  rent_penalty_paid: int | None

  @computed_field
  @property
  def rent_principal_paid(self) -> int | None:
    if (
      self.type != OperationType.RENT
      or self.rent_penalty_paid is None
    ):
      return None

    return -self.amount - self.rent_penalty_paid


class OperationHistoryOut(BaseModel):
  operations: list[HistoryOperationOut]

  next_cursor: str | None
