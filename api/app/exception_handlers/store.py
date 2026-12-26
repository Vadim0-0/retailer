from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from ..services.store import (
  AutomationError,
  DevelopmentError,
  FuturePeriodError,
  InsufficientBalanceError,
  InsufficientCapacityError,
  InsufficientStockError,
  OperationRequestConflictError,
  ProductUnavailableError,
  RentOverpaymentError,
  SalePriceConflictError,
  SalePriceLimitError,
  StoreInactiveError,
  StoreNotFoundError,
  WithdrawalLimitExceededError,
)


def register_store_exception_handlers(
  app: FastAPI,
) -> None:

  @app.exception_handler(StoreNotFoundError)
  async def store_not_found_handler(
    request: Request,
    exc: StoreNotFoundError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_404_NOT_FOUND,
      content={
        "code": "STORE_NOT_FOUND",
        "detail": str(exc),
        "store_id": exc.store_id,
      },
    )

  @app.exception_handler(StoreInactiveError)
  async def store_inactive_handler(
    request: Request,
    exc: StoreInactiveError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "STORE_INACTIVE",
        "detail": str(exc),
        "store_id": exc.store_id,
      },
    )

  @app.exception_handler(ProductUnavailableError)
  async def product_unavailable_handler(
    request: Request,
    exc: ProductUnavailableError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "PRODUCT_UNAVAILABLE",
        "detail": str(exc),
        "product_id": exc.product_id,
      },
    )

  @app.exception_handler(InsufficientBalanceError)
  async def insufficient_balance_handler(
    request: Request,
    exc: InsufficientBalanceError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "INSUFFICIENT_BALANCE",
        "detail": str(exc),
        "available": exc.available,
        "required": exc.required,
        "missing": exc.missing,
      },
    )

  @app.exception_handler(InsufficientCapacityError)
  async def insufficient_capacity_handler(
    request: Request,
    exc: InsufficientCapacityError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "INSUFFICIENT_CAPACITY",
        "detail": str(exc),
        "available": exc.available,
        "required": exc.required,
        "missing": exc.missing,
      },
    )

  @app.exception_handler(OperationRequestConflictError)
  async def operation_request_conflict_handler(
    request: Request,
    exc: OperationRequestConflictError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "OPERATION_REQUEST_CONFLICT",
        "detail": str(exc),
        "request_id": str(exc.request_id),
      },
    )

  @app.exception_handler(InsufficientStockError)
  async def insufficient_stock_handler(
    request: Request,
    exc: InsufficientStockError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "INSUFFICIENT_STOCK",
        "detail": str(exc),
        "product_id": exc.product_id,
        "available": exc.available,
        "required": exc.required,
        "missing": exc.missing,
      },
    )

  @app.exception_handler(WithdrawalLimitExceededError)
  async def withdrawal_limit_exceeded_handler(
    request: Request,
    exc: WithdrawalLimitExceededError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "WITHDRAWAL_LIMIT_EXCEEDED",
        "detail": str(exc),
        "available": exc.available,
        "required": exc.required,
        "missing": exc.missing,
        "minimum_balance": exc.minimum_balance,
      },
    )

  @app.exception_handler(FuturePeriodError)
  async def future_period_handler(
    request: Request,
    exc: FuturePeriodError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
      content={
        "code": "FUTURE_PERIOD",
        "detail": str(exc),
        "current_day": exc.current_day,
      },
    )

  @app.exception_handler(SalePriceConflictError)
  async def price_conflict_handler(
    request: Request,
    exc: SalePriceConflictError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "SALE_PRICE_CONFLICT",
        "detail": str(exc),
        "product_id": exc.product_id,
        "expected_sale_price": exc.expected,
        "current_sale_price": exc.current,
      },
    )

  @app.exception_handler(SalePriceLimitError)
  async def price_limit_handler(
    request: Request,
    exc: SalePriceLimitError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
      content={
        "code": "SALE_PRICE_LIMIT_EXCEEDED",
        "detail": str(exc),
        "product_id": exc.product_id,
        "sale_price": exc.requested,
        "max_sale_price": exc.maximum,
      },
    )

  @app.exception_handler(RentOverpaymentError)
  async def rent_overpayment_handler(
    request: Request,
    exc: RentOverpaymentError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "RENT_OVERPAYMENT",
        "detail": str(exc),
        "debt": exc.debt,
        "requested": exc.requested,
      },
    )

  @app.exception_handler(DevelopmentError)
  async def development_error_handler(
    request: Request,
    exc: DevelopmentError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "DEVELOPMENT_UNAVAILABLE",
        "detail": str(exc),
        "missing_sales": exc.missing_sales,
        "missing_money": exc.missing_money,
      },
    )

  @app.exception_handler(AutomationError)
  async def automation_error_handler(
    request: Request,
    exc: AutomationError,
  ) -> JSONResponse:
    return JSONResponse(
      status_code=status.HTTP_409_CONFLICT,
      content={
        "code": "AUTOMATION_UNAVAILABLE",
        "detail": str(exc),
      },
    )
