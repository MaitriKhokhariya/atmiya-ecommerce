#!/bin/bash
set -e

echo "=========================================================="
echo "  Starting Atmiya Multi-Vendor E-Commerce Container       "
echo "  Environment: ${DJANGO_SETTINGS_MODULE:-config.settings.production}"
echo "=========================================================="

# Function to wait for PostgreSQL
wait_for_postgres() {
    if [ -n "$DATABASE_URL" ] || [ -n "$POSTGRES_HOST" ]; then
        HOST="${POSTGRES_HOST:-db}"
        PORT="${POSTGRES_PORT:-5432}"
        echo "--> Waiting for PostgreSQL at ${HOST}:${PORT}..."
        while ! nc -z "$HOST" "$PORT"; do
            sleep 1
        done
        echo "--> PostgreSQL is ready and accepting connections."
    fi
}

# Function to wait for Redis
wait_for_redis() {
    if [ -n "$REDIS_URL" ] || [ -n "$REDIS_HOST" ]; then
        HOST="${REDIS_HOST:-redis}"
        PORT="${REDIS_PORT:-6379}"
        echo "--> Waiting for Redis at ${HOST}:${PORT}..."
        while ! nc -z "$HOST" "$PORT"; do
            sleep 1
        done
        echo "--> Redis is ready."
    fi
}

# Run service readiness checks
wait_for_postgres
wait_for_redis

# Execute database migrations and static files collection on web container startup
if [ "$1" = "gunicorn" ] || [ "$1" = "python" -a "$2" = "manage.py" -a "$3" = "runserver" ]; then
    echo "--> Running database migrations..."
    python manage.py migrate --noinput

    echo "--> Collecting static assets..."
    python manage.py collectstatic --noinput

    # Optional seed initial data flag
    if [ "${SEED_INITIAL_DATA:-false}" = "true" ] || [ "${SEED_INITIAL_DATA:-false}" = "1" ]; then
        echo "--> Seeding sample marketplace catalog and vendors..."
        python manage.py seed_data || echo "--> Seed command completed or already seeded."
    fi
fi

echo "--> Executing application command: $@"
exec "$@"
