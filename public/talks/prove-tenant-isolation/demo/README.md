Needs PostgreSQL 16 or later and a superuser on a test server. It drops and recreates a database named tenants_demo.

    psql -d postgres -f setup.sql
    psql -d tenants_demo -f prove.sql
    psql -d tenants_demo -f traps.sql
