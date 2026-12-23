-- Production PostgreSQL Security Script
-- Creates dedicated read-only role and user for SQL Executor Agent

-- 1. Create the read-only user if it doesn't already exist
DO
$do$
BEGIN
   IF NOT EXISTS (
      SELECT FROM pg_catalog.pg_roles
      WHERE rolname = 'readonly_user') THEN

      CREATE ROLE readonly_user WITH LOGIN PASSWORD 'readonly_pass';
   END IF;
END
$do$;

-- 2. Grant CONNECT on the target database
GRANT CONNECT ON DATABASE ecommerce_db TO readonly_user;

-- 3. Connect to target database context (Run these inside ecommerce_db)
-- \c ecommerce_db

-- 4. Grant USAGE on public schema
GRANT USAGE ON SCHEMA public TO readonly_user;

-- 5. Grant SELECT ONLY on all existing tables in public schema
GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_user;

-- 6. Ensure future tables created also have SELECT only
ALTER DEFAULT PRIVILEGES IN SCHEMA public
GRANT SELECT ON TABLES TO readonly_user;

-- 7. Revoke execution and modification privileges explicitly
REVOKE CREATE ON SCHEMA public FROM readonly_user;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA public FROM readonly_user;

-- 8. Enforce read-only transaction mode and statement timeout (15 seconds)
ALTER ROLE readonly_user SET default_transaction_read_only = on;
ALTER ROLE readonly_user SET statement_timeout = '15000ms';
