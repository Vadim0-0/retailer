#!/bin/sh

set -e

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