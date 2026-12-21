from redis.asyncio import Redis

from .config import settings

redis = Redis.from_url(
  settings.redis_url,
  encoding="utf-8",
  decode_responses=True,
  socket_connect_timeout=5,
  socket_timeout=5,
)


async def close_redis() -> None:
  await redis.aclose()


async def cache_version(key: str) -> str:
  raw_version = await redis.get(key)
  return raw_version.decode() if isinstance(raw_version, bytes) else (raw_version or "0")
