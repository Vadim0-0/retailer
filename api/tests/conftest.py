from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
  AsyncEngine,
  AsyncSession,
  async_sessionmaker,
  create_async_engine,
)

from app.config import settings
from app.database import get_db
from app.main import app

pytest_plugins = [
  "tests.fixtures.catalog",
  "tests.fixtures.game",
]


@pytest.fixture(scope="session")
async def test_engine() -> AsyncIterator[AsyncEngine]:
  url = settings.sqlalchemy_test_database_url

  if (
    url.database != "retailer_test"
    or url.host != "db-test"
    or settings.postgres_db != "retailer_test"
  ):
    raise RuntimeError("Unsafe test database configuration")

  engine = create_async_engine(
    url,
    echo=False,
    pool_pre_ping=True,
  )

  try:
    async with engine.connect() as connection:
      database_name = await connection.scalar(
        text("SELECT current_database()"),
      )

      if database_name != "retailer_test":
        raise RuntimeError("Connected to a non-test database")

    yield engine

  finally:
    await engine.dispose()


@pytest.fixture
async def sessions(
  test_engine: AsyncEngine,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
  async with test_engine.connect() as connection:
    transaction = await connection.begin()

    try:
      factory = async_sessionmaker(
        bind=connection,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        join_transaction_mode="create_savepoint",
      )

      yield factory

    finally:
      if transaction.is_active:
        await transaction.rollback()
      else:
        pytest.fail("Внешняя транзакция теста была завершена преждевременно")


@pytest.fixture
async def db(
  sessions: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
  async with sessions() as session:
    yield session


@pytest.fixture
async def client(
  sessions: async_sessionmaker[AsyncSession],
  monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[AsyncClient]:

  async def override_get_db() -> AsyncIterator[AsyncSession]:
    async with sessions() as session:
      yield session

  monkeypatch.setitem(
    app.dependency_overrides,
    get_db,
    override_get_db,
  )

  transport = ASGITransport(app=app)

  async with AsyncClient(
    transport=transport,
    base_url="http://test",
  ) as http_client:
    yield http_client
