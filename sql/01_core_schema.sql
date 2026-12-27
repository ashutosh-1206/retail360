-- Retail360 source system: core tables (customers, products, orders)

CREATE TABLE customers (
    customer_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    first_name      TEXT        NOT NULL,
    last_name       TEXT,
    email           TEXT,
    phone           TEXT,
    city            TEXT,
    country         TEXT,
    signup_channel  TEXT        NOT NULL,   -- 'ecommerce' or 'store'
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE products (
    product_id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku             TEXT        NOT NULL UNIQUE,
    product_name    TEXT        NOT NULL,
    category        TEXT,
    brand           TEXT,
    unit_price      NUMERIC(12,2) NOT NULL CHECK (unit_price >= 0),
    cost_price      NUMERIC(12,2) CHECK (cost_price >= 0),
    is_active       BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE orders (
    order_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id     BIGINT      NOT NULL REFERENCES customers (customer_id),
    channel         TEXT        NOT NULL,   -- 'ecommerce' or 'store'
    store_id        INT,                    -- NULL for online orders
    order_status    TEXT        NOT NULL,   -- placed, shipped, delivered, cancelled
    order_ts        TIMESTAMPTZ NOT NULL,
    total_amount    NUMERIC(12,2) NOT NULL CHECK (total_amount >= 0),
    currency        CHAR(3)     NOT NULL DEFAULT 'INR',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);