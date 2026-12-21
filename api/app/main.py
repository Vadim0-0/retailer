from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .config import settings
from .database import engine
from .redis import redis


@asynccontextmanager
async def lifespan(app: FastAPI):
  yield

  await redis.aclose()
  await engine.dispose()


app = FastAPI(
  title="Retailer",
  version="0.1.0",
  lifespan=lifespan,
)


@app.get("/health", tags=["System"])
async def health_check():
  try:
    async with engine.connect() as connection:
      await connection.execute(
        text("SELECT 1"),
      )

    await redis.ping()

  except SQLAlchemyError, RedisError, OSError:
    raise HTTPException(
      status_code=503,
      detail="Database or Redis is unavailable",
    )

  return {
    "status": "ok",
    "database": "connected",
    "redis": "connected",
    "ollama_enabled": settings.ollama_enabled,
  }
