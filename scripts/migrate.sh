#!/usr/bin/env bash
set -euo pipefail

echo "Waiting for database..."
until python -c "import socket; s=socket.create_connection(('db',5432),2); s.close()"; do
  sleep 1
done

alembic upgrade head
echo "Migrations applied."
