#!/usr/bin/env bash
# =============================================================================
# TURAB — development database reset
# Ref: IMPLEMENTATION_SLICES_v0.2.md, Slice -1 ("migration reset script for
#      development").
#
# Drops and rebuilds the development database from the FROZEN baseline, then
# optionally loads developer fixtures. Never use against a shared database.
#
# Usage:
#   db/dev/reset_db.sh              # schema + master seed
#   db/dev/reset_db.sh --fixtures   # schema + master seed + dev fixtures
# Env:
#   PGDATABASE (default turab_dev), plus standard PG* variables.
#   TURAB_RESET_REVISION (default head): the revision to stop at. For the tests
#   of one migration: from 0012 on, head cannot be brought down (Slice 10).
#   TURAB_APP_PASSWORD (default turab_app): the development password of the role
#   turab_app, used only when this script creates that role.
# =============================================================================
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DB_DIR="$REPO_ROOT/docs/handoff/04_DATABASE"
: "${PGDATABASE:=turab_dev}"
export PGDATABASE

WITH_FIXTURES=0
[[ "${1:-}" == "--fixtures" ]] && WITH_FIXTURES=1

case "$PGDATABASE" in
  *prod*|*production*|*staging*)
    echo "refusing to reset '$PGDATABASE': name looks non-development" >&2
    exit 2 ;;
esac

step() { printf '\n\033[1m==> %s\033[0m\n' "$1"; }

step "Dropping and recreating $PGDATABASE"
dropdb --if-exists "$PGDATABASE"
createdb "$PGDATABASE"

step "Applying frozen baseline"
psql -v ON_ERROR_STOP=1 -q -f "$DB_DIR/schema_v0.2.3.sql"
psql -v ON_ERROR_STOP=1 -q -f "$DB_DIR/seed_master_data_v0.2.3.sql"

# R14.4: the frozen schema IS the initial migration, so the database is
# STAMPED at that revision rather than migrated up to it. Without this the
# database carries no alembic_version, and the next `alembic upgrade head`
# would try to apply the baseline again on top of itself and fail.
#
# Not `alembic stamp` directly: that writes a version row and verifies
# nothing. stamp_baseline.py refuses unless the database is structurally
# identical to one built from the frozen schema, because a stamp ASSERTS that
# revision is already present and a false assertion surfaces much later, as a
# migration half-applying to a structure the history only claimed it had.
step "Stamping the initial Alembic revision (structure verified)"
if [[ -x "$REPO_ROOT/.venv/bin/python" ]]; then
  PYTHON="$REPO_ROOT/.venv/bin/python"
else
  PYTHON="python3"
fi
# Built from the same PG* variables psql just used, so the stamp cannot land
# on a different database than the schema did. PGPORT is included: omitting it
# would let a non-default port succeed for psql and silently fail here.
STAMP_URL="${TURAB_DATABASE_URL:-postgresql+psycopg://${PGUSER:-$USER}@${PGHOST:-/var/run/postgresql}:${PGPORT:-5432}/$PGDATABASE}"
TURAB_DATABASE_URL="$STAMP_URL" "$PYTHON" "$REPO_ROOT/db/dev/stamp_baseline.py"

# The stamp marks the BASELINE. Migrations after it (additive data, new
# objects) still have to run, or a freshly reset database would be missing
# everything added since the freeze.
step "Applying migrations after the baseline"
if [[ -x "$REPO_ROOT/.venv/bin/alembic" ]]; then ALEMBIC="$REPO_ROOT/.venv/bin/alembic"; else ALEMBIC="alembic"; fi
( cd "$REPO_ROOT" && TURAB_DATABASE_URL="$STAMP_URL" "$ALEMBIC" upgrade "${TURAB_RESET_REVISION:-head}" )

# The application refuses the owner's role (K06, docs/gate/K06_PLAN.md): it needs
# one of its own. Only at head: the privileges are those of head's tables.
if [[ "${TURAB_RESET_REVISION:-head}" == head ]]; then
  step "Provisioning the application's role: turab_app"
  psql -v ON_ERROR_STOP=1 -q -v password="${TURAB_APP_PASSWORD:-turab_app}" <<'SQL'
SELECT format('CREATE ROLE turab_app LOGIN PASSWORD %L', :'password')
 WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'turab_app') \gexec
SQL
  TURAB_DATABASE_URL="$STAMP_URL" "$PYTHON" "$REPO_ROOT/db/ops/provision_app_role.py" --role turab_app
fi

if [[ $WITH_FIXTURES -eq 1 ]]; then
  step "Loading development fixtures"
  psql -v ON_ERROR_STOP=1 -q -f "$REPO_ROOT/db/fixtures/dev_fixtures.sql"
fi

step "Ready"
psql -tAc "SELECT 'schema_version=' || value FROM turab.schema_metadata WHERE key='schema_version'"
psql -tAc "SELECT 'locations=' || count(*) FROM turab.locations"
[[ $WITH_FIXTURES -eq 1 ]] && psql -tAc "SELECT 'parties=' || count(*) FROM turab.parties"
printf '\n\033[1;32m%s reset from the frozen baseline\033[0m\n' "$PGDATABASE"
