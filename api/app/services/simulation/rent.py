from sqlalchemy.ext.asyncio import AsyncSession

from ...models import RentAccrual, Store


def calculate_rent_penalty(
  principal: int,
  rate_bps: int,
) -> int:
  return (
    principal * rate_bps + 5_000
  ) // 10_000


def accrue_rent(
  db: AsyncSession,
  store: Store,
  day: int,
) -> RentAccrual:
  penalty = calculate_rent_penalty(
    principal=store.rent_principal,
    rate_bps=store.rent_penalty_bps,
  )

  accrual = RentAccrual(
    store_id=store.id,
    game_day=day,
    rent_amount=store.daily_rent,
    principal_before=store.rent_principal,
    penalty_before=store.rent_penalty,
    rate_bps=store.rent_penalty_bps,
    penalty_amount=penalty,
  )

  store.rent_principal += accrual.rent_amount

  store.rent_penalty += penalty

  db.add(accrual)

  return accrual