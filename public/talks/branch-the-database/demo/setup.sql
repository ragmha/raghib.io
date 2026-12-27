-- Demo data. No real customers.
DROP DATABASE IF EXISTS shop_demo_branch;
DROP DATABASE IF EXISTS shop_demo;
DROP ROLE IF EXISTS demo_agent;
DROP ROLE IF EXISTS demo_release;
CREATE ROLE demo_agent LOGIN;
CREATE ROLE demo_release LOGIN;
CREATE DATABASE shop_demo OWNER demo_release;
REVOKE CONNECT ON DATABASE shop_demo FROM PUBLIC;
\c shop_demo
SET ROLE demo_release;
CREATE TABLE orders (id int PRIMARY KEY, email text NOT NULL, status text, total_cents int NOT NULL);
INSERT INTO orders
SELECT n, 'person' || n || '@example.com', CASE WHEN n % 50 = 0 THEN NULL ELSE 'paid' END, 100 + n % 900
FROM generate_series(1, 100000) AS n;
