#!/bin/sh

set -e

if [ "${APP_ENV:-}" = "testing" ]; then
  if [ "${POSTGRES_HOST:-}" != "db-test" ] ||
     [ "${POSTGRES_DB:-}" != "retailer_test" ]; then
    echo "Unsafe test database configuration" >&2
    exit 1
  fi
fi

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
  echo "Running database migrations..."

  alembic upgrade head
fi

if [ "${SEED_GAME_DATA:-false}" = "true" ]; then
  echo "Seeding game data..."

  python -m app.scripts.seed
fi

echo "Starting application..."

exec "$@"