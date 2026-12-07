-- 1. Schema privileges
GRANT USAGE, CREATE ON SCHEMA public TO ecommerce_app, ecommerce_admin;
GRANT USAGE ON SCHEMA public TO ecommerce_analyst, ecommerce_management;

-- 2. Admin: full CRUD on all existing tables
GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA public
TO ecommerce_admin;

-- 3. Analyst: read-only access to analytics tables
GRANT SELECT ON
    gold_sales_daily,
    gold_product_performance,
    gold_customer_satisfaction,
    ecommerce_market_benchmarks,
    gold_review_comment_analysis
TO ecommerce_analyst;

-- 4. Application: full access to existing tables
GRANT ALL PRIVILEGES
ON ALL TABLES IN SCHEMA public
TO ecommerce_app;

-- 5. Sequence privileges
GRANT ALL PRIVILEGES
ON ALL SEQUENCES IN SCHEMA public
TO ecommerce_admin, ecommerce_app;

-- 6. Default privileges for future tables created by ecommerce_app
ALTER DEFAULT PRIVILEGES FOR ROLE ecommerce_app IN SCHEMA public
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO ecommerce_admin;

ALTER DEFAULT PRIVILEGES FOR ROLE ecommerce_app IN SCHEMA public
GRANT SELECT ON TABLES TO ecommerce_analyst;

ALTER DEFAULT PRIVILEGES FOR ROLE ecommerce_app IN SCHEMA public
GRANT ALL PRIVILEGES ON TABLES TO ecommerce_app;

-- 7. Default privileges for future sequences created by ecommerce_app
ALTER DEFAULT PRIVILEGES FOR ROLE ecommerce_app IN SCHEMA public
GRANT ALL PRIVILEGES ON SEQUENCES TO ecommerce_admin;

ALTER DEFAULT PRIVILEGES FOR ROLE ecommerce_app IN SCHEMA public
GRANT ALL PRIVILEGES ON SEQUENCES TO ecommerce_app;