-- Copy the database, hide the emails, and hand the copy to the agent. The agent never gets a way into shop_demo.
DROP DATABASE IF EXISTS shop_demo_branch;
CREATE DATABASE shop_demo_branch TEMPLATE shop_demo;
REVOKE CONNECT ON DATABASE shop_demo_branch FROM PUBLIC;
\c shop_demo_branch
UPDATE orders SET email = 'user' || id || '@masked.invalid';
ALTER TABLE orders OWNER TO demo_agent;
GRANT CONNECT ON DATABASE shop_demo_branch TO demo_agent;
GRANT CREATE ON SCHEMA public TO demo_agent;
