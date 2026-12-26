from uuid import UUID


class StoreError(Exception):
  """Base store service exception."""


class StoreNotFoundError(StoreError):
  def __init__(self, store_id: int):
    self.store_id = store_id

    super().__init__(f"Магазин с ID {store_id} не найден")


class StoreInactiveError(StoreError):
  def __init__(self, store_id: int):
    self.store_id = store_id

    super().__init__(f"Магазин с ID {store_id} закрыт")


class ProductUnavailableError(StoreError):
  def __init__(self, product_id: int):
    self.product_id = product_id

    super().__init__(f"Товар с ID {product_id} недоступен для этой торговой точки")


class InsufficientBalanceError(StoreError):
  def __init__(
    self,
    available: int,
    required: int,
  ):
    self.available = available
    self.required = required
    self.missing = required - available

    super().__init__("Недостаточно денег для проведения операции")


class InsufficientCapacityError(StoreError):
  def __init__(
    self,
    available: int,
    required: int,
  ):
    self.available = available
    self.required = required
    self.missing = required - available

    super().__init__("Недостаточно свободного места на складе")


class OperationRequestConflictError(StoreError):
  def __init__(self, request_id: UUID):
    self.request_id = request_id

    super().__init__("Идентификатор запроса уже использован для другой операции")


class InsufficientStockError(StoreError):
  def __init__(
    self,
    product_id: int,
    available: int,
    required: int,
  ):
    self.product_id = product_id
    self.available = available
    self.required = required
    self.missing = required - available

    super().__init__(f"Недостаточно товара с ID {product_id} на складе")


class WithdrawalLimitExceededError(StoreError):
  def __init__(
    self,
    available: int,
    required: int,
    minimum_balance: int,
  ):
    self.available = available
    self.required = required
    self.minimum_balance = minimum_balance
    self.missing = required - available

    super().__init__(
      "Сумма вывода превышает доступный лимит. Необходимо оставить резерв на балансе магазина"
    )


class FuturePeriodError(StoreError):
  def __init__(
    self,
    current_day: int,
  ):
    self.current_day = current_day

    super().__init__(
      f"Нельзя получить отчёт за будущий период. Текущий игровой день: {current_day}"
    )


class SalePriceConflictError(StoreError):
  def __init__(
    self,
    product_id: int,
    expected: int,
    current: int,
  ) -> None:
    self.product_id = product_id
    self.expected = expected
    self.current = current

    super().__init__("Цена товара уже изменилась. Обнови данные склада.")


class SalePriceLimitError(StoreError):
  def __init__(
    self,
    product_id: int,
    requested: int,
    maximum: int,
  ) -> None:
    self.product_id = product_id
    self.requested = requested
    self.maximum = maximum

    super().__init__("Цена продажи превышает допустимый максимум.")


class RentOverpaymentError(StoreError):
  def __init__(
    self,
    debt: int,
    requested: int,
  ):
    self.debt = debt
    self.requested = requested

    super().__init__("Сумма платежа превышает задолженность по аренде")


class DevelopmentError(StoreError):
  def __init__(
    self,
    detail: str,
    *,
    missing_sales: int | None = None,
    missing_money: int | None = None,
  ):
    self.missing_sales = missing_sales

    self.missing_money = missing_money

    super().__init__(detail)


class AutomationError(StoreError):
  """Ошибка настройки автоматической закупки."""
