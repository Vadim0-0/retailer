from datetime import datetime
from typing import Any, Literal

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  computed_field,
)

from ..enums import StoreStage


class RulePut(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
    strict=True,
  )

  min_quantity: int = Field(
    ge=0,
    le=2**31 - 1,
    description="Порог остатка для автоматической закупки",
  )

  order_quantity: int = Field(
    gt=0,
    le=2**31 - 1,
    description="Количество закупаемого товара",
  )

  is_enabled: bool = Field(
    description="Включена ли автоматическая закупка",
  )


class RuleOut(RulePut):
  model_config = ConfigDict(
    from_attributes=True,
  )

  id: int

  inventory_id: int

  last_triggered_day: int | None


class RuleRow(BaseModel):
  product_id: int

  quantity: int

  rule: RuleOut


class AutomationOut(BaseModel):
  store_id: int

  required_stage: StoreStage = StoreStage.STORE

  unlocked: bool

  rules: list[RuleRow]

  @computed_field
  @property
  def rules_count(self) -> int:
    return len(self.rules)

  @computed_field
  @property
  def enabled_rules_count(self) -> int:
    return sum(row.rule.is_enabled for row in self.rules)

  @computed_field
  @property
  def disabled_rules_count(self) -> int:
    return self.rules_count - self.enabled_rules_count

  @computed_field
  @property
  def is_enabled(self) -> bool:
    return self.unlocked and self.enabled_rules_count > 0


class LogOut(BaseModel):
  model_config = ConfigDict(
    from_attributes=True,
  )

  id: int

  rule_id: int

  game_day: int

  operation_id: int | None

  status: Literal[
    "success",
    "skipped",
    "failed",
  ]

  message: str

  snapshot: dict[str, Any]

  created_at: datetime


class LogsOut(BaseModel):
  logs: list[LogOut]

  next_cursor: int | None
