#!/usr/bin/env bash
set -Eeuo pipefail

# Render's Root Directory is backend. Resolve all app/migration paths from this file
# so dashboard working-directory changes cannot silently point at another database.
cd "$(dirname "${BASH_SOURCE[0]}")"
export FLASK_APP=wsgi
export PYTHONUNBUFFERED=1

on_error() {
  local status=$?
  echo "[render-migrate] ERROR: startup migration/check failed (exit ${status}); Gunicorn must not start." >&2
  exit "$status"
}
trap on_error ERR

migration_dir="${PWD}/migrations"
echo "[render-migrate] cwd=${PWD} FLASK_APP=${FLASK_APP} migrations=${migration_dir}"
test -f app/__init__.py
test -f wsgi.py
test -f "${migration_dir}/env.py"
test -n "${DATABASE_URL:-}" || { echo '[render-migrate] ERROR: DATABASE_URL is not set.' >&2; exit 1; }

# Log only non-secret connection metadata; never emit the username/password or full URL.
python - <<'PY'
from sqlalchemy.engine import make_url
from app import create_app

url = make_url(create_app().config['SQLALCHEMY_DATABASE_URI'])
print(
    '[render-migrate] target='
    f'driver:{url.drivername} host:{url.host or "local"} '
    f'database:{url.database or "default"} sslmode:{url.query.get("sslmode", "unset")}',
    flush=True,
)
PY

echo '[render-migrate] running: flask --app wsgi db upgrade --directory migrations'
flask --app wsgi db upgrade --directory "${migration_dir}"
echo '[render-migrate] Alembic upgrade completed.'

# Show the revision actually applied and fail if model metadata and the target DB diverge.
echo '[render-migrate] running: flask --app wsgi db current --directory migrations'
flask --app wsgi db current --directory "${migration_dir}"
echo '[render-migrate] running: flask --app wsgi db check --directory migrations'
flask --app wsgi db check --directory "${migration_dir}"

# Exercise the same readiness endpoint Render uses before allowing Gunicorn to serve.
python - <<'PY'
from app import create_app

response = create_app().test_client().get('/api/health')
payload = response.get_json(silent=True) or {'body': response.get_data(as_text=True)}
print(f'[render-migrate] /api/health HTTP {response.status_code}: {payload}', flush=True)
if response.status_code != 200 or payload.get('database') != 'ok':
    raise SystemExit(1)
PY

echo '[render-migrate] schema and health checks passed; safe to start Gunicorn.'
