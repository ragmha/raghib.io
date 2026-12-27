-- Each line says what should happen. Any FAIL is a leak between tenants.
\set QUIET on
\pset tuples_only on
\pset format unaligned
SET ROLE demo_app;
BEGIN; SET LOCAL app.tenant = 'red';
SELECT CASE WHEN count(*) = 2 THEN 'pass' ELSE 'FAIL' END || '  red sees its own 2 rows' FROM chunks;
SELECT CASE WHEN count(*) = 0 THEN 'pass' ELSE 'FAIL' END || '  red asks for blue by id, gets nothing' FROM chunks WHERE id = 3;
COMMIT;
SELECT CASE WHEN count(*) = 0 THEN 'pass' ELSE 'FAIL' END || '  no tenant set, no rows' FROM chunks;
CREATE FUNCTION pg_temp.write_into_blue() RETURNS text LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO chunks VALUES (99, 'blue', 'planted by red');
  RETURN 'FAIL';
EXCEPTION WHEN insufficient_privilege THEN
  RETURN 'pass';
END $$;
BEGIN; SET LOCAL app.tenant = 'red';
SELECT pg_temp.write_into_blue() || '  red cannot write into blue';
ROLLBACK;
