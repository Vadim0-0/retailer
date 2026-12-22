from enum import StrEnum


class OperationType(StrEnum):
  INITIAL_BALANCE = "initial_balance"
  PURCHASE = "purchase"
  SALE = "sale"
  WITHDRAWAL = "withdrawal"
  UPGRADE = "upgrade"
  RENT = "rent"
  DELIVERY = "delivery"


class OperationSource(StrEnum):
  PLAYER = "player"
  AUTOMATION = "automation"
  SIMULATION = "simulation"
  SYSTEM = "system"
