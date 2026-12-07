-- 1. Create group roles
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecommerce_admin') THEN
        CREATE ROLE ecommerce_admin NOLOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecommerce_analyst') THEN
        CREATE ROLE ecommerce_analyst NOLOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecommerce_management') THEN
        CREATE ROLE ecommerce_management NOLOGIN;
    END IF;
END
$$;

-- 2. Create login accounts
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecommerce_admin_user') THEN
        CREATE ROLE ecommerce_admin_user LOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecommerce_analyst_user') THEN
        CREATE ROLE ecommerce_analyst_user LOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecommerce_management_user') THEN
        CREATE ROLE ecommerce_management_user LOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecommerce_app') THEN
        CREATE ROLE ecommerce_app LOGIN;
    END IF;
END
$$;

-- 3. Assign login accounts to group roles
GRANT ecommerce_admin TO ecommerce_admin_user;
GRANT ecommerce_analyst TO ecommerce_analyst_user;
GRANT ecommerce_management TO ecommerce_management_user;