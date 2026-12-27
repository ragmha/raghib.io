Needs PostgreSQL 14 or later and a superuser on a test server. It drops and recreates two databases, shop_demo and
shop_demo_branch, and two roles, demo_agent and demo_release. All data is made up. The last step connects as demo_agent
without a password, so the server has to allow local connections with trust authentication.

    bash run.sh

This makes a branch with CREATE DATABASE ... TEMPLATE, which copies the files and needs nobody connected to the source.
That is fine for a demo and wrong for a busy production database. Use your provider's branch feature there.
