-- Two ways the same policy stops protecting you.
\set QUIET on
\pset tuples_only on
\pset format unaligned
SET ROLE demo_owner;
SELECT 'owner, no tenant set:        ' || count(*) || ' rows' FROM chunks;
ALTER TABLE chunks FORCE ROW LEVEL SECURITY;
SELECT 'owner, after FORCE:          ' || count(*) || ' rows' FROM chunks;
SET ROLE demo_app;
SET app.tenant = 'red';
SELECT 'next request, after SET:     ' || count(*) || ' rows left over' FROM chunks;
RESET app.tenant;
BEGIN; SET LOCAL app.tenant = 'red'; COMMIT;
SELECT 'next request, after SET LOCAL: ' || count(*) || ' rows left over' FROM chunks;
