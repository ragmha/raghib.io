-- Each line says what should happen. Any FAIL is a leak between tenants, and psql then exits with status 3.
\set QUIET on
\set ON_ERROR_STOP on
\set leaks no
SET ROLE demo_app;
BEGIN; SET LOCAL app.tenant = 'red';
SELECT count(*) = 2 AS ok FROM chunks \gset
\if :ok
  \echo 'pass  red sees its own 2 rows'
\else
  \echo 'FAIL  red sees its own 2 rows'
  \set leaks yes
\endif
SELECT count(*) = 0 AS ok FROM chunks WHERE id = 3 \gset
\if :ok
  \echo 'pass  red asks for blue by id, gets nothing'
\else
  \echo 'FAIL  red asks for blue by id, gets nothing'
  \set leaks yes
\endif
COMMIT;
SELECT count(*) = 0 AS ok FROM chunks \gset
\if :ok
  \echo 'pass  no tenant set, no rows'
\else
  \echo 'FAIL  no tenant set, no rows'
  \set leaks yes
\endif
CREATE FUNCTION pg_temp.blue_is_safe() RETURNS boolean LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO chunks VALUES (99, 'blue', 'planted by red');
  RETURN false;
EXCEPTION WHEN insufficient_privilege THEN
  RETURN true;
END $$;
BEGIN; SET LOCAL app.tenant = 'red';
SELECT pg_temp.blue_is_safe() AS ok \gset
\if :ok
  \echo 'pass  red cannot write into blue'
\else
  \echo 'FAIL  red cannot write into blue'
  \set leaks yes
\endif
ROLLBACK;
\if :leaks
  DO $$ BEGIN RAISE EXCEPTION 'tenants are not isolated'; END $$;
\endif
