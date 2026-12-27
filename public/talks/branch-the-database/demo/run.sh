#!/bin/bash
# One bad migration, one good one, and a check that only the good one passes.
set -euo pipefail
cd "$(dirname "$0")"
export PGOPTIONS='-c client_min_messages=warning'
FACTS="SELECT count(*) || ' rows, ' || sum(total_cents) || ' cents' FROM orders"
quiet() { psql -qX -v ON_ERROR_STOP=1 "$@" >/dev/null; }
facts() { psql -qXAt -d "$1" -c "$FACTS"; }

quiet -d postgres -f setup.sql
before=$(facts shop_demo)
echo "production       $before"

for migration in migration_bad.sql migration_good.sql; do
  quiet -d postgres -f branch.sql                                  # a fresh branch each time
  quiet -d shop_demo_branch -c 'SET ROLE demo_agent' -f "$migration"
  after=$(facts shop_demo_branch)
  echo; echo "$migration"; echo "  branch         $after"
  if [ "$after" = "$before" ]; then
    echo "  check          pass: apply it to production"
    quiet -d shop_demo -1 -c 'SET ROLE demo_release' -f "$migration"
  else
    echo "  check          STOP: rows or money changed"
  fi
  echo "  production     $(facts shop_demo)"
done

echo; echo "agent tries production"
psql -qX "dbname=shop_demo user=demo_agent" -c 'DELETE FROM orders' 2>&1 | sed 's/^/  /' || true
quiet -d postgres -c 'DROP DATABASE shop_demo_branch'              # branches are for throwing away
