-- Demo data. No real tenants. The owner role creates the table; the app role only queries it.
DROP DATABASE IF EXISTS tenants_demo;
DROP ROLE IF EXISTS demo_owner; DROP ROLE IF EXISTS demo_app;
CREATE ROLE demo_owner; CREATE ROLE demo_app;
CREATE DATABASE tenants_demo OWNER demo_owner;
\c tenants_demo
SET ROLE demo_owner;
CREATE TABLE chunks (id int PRIMARY KEY, tenant_id text NOT NULL, body text NOT NULL);
INSERT INTO chunks VALUES (1,'red','red price list'),(2,'red','red contract'),(3,'blue','blue price list');
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_rows ON chunks USING (tenant_id = current_setting('app.tenant', true));
GRANT SELECT, INSERT ON chunks TO demo_app;
