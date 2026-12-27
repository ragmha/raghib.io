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
status=0                                                           # rolled back, in case it does get in
answer=$(psql -qX "dbname=shop_demo user=demo_agent" -c BEGIN -c 'DELETE FROM orders' -c ROLLBACK 2>&1) || status=$?
sed 's/^/  /' <<< "$answer"
quiet -d postgres -c 'DROP DATABASE shop_demo_branch'              # branches are for throwing away
# Only this refusal proves it. Getting in, even without a right to delete, or a failed login doesn't.
if [ "$status" = 0 ] || [[ "$answer" != *'permission denied for database "shop_demo"'* ]]; then
  echo "  check          STOP: not proven that the agent is kept out"; exit 1
fi
