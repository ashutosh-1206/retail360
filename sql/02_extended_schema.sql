-- Retail360 source system: stores, warehouses, order items, payments,
-- returns, inventory, shipments

CREATE TABLE stores (
    store_id        INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    store_name      TEXT NOT NULL,
    city            TEXT,
    country         TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE warehouses (
    warehouse_id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    warehouse_name  TEXT NOT NULL,
    city            TEXT,
    country         TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- orders.store_id was created without a reference; now that stores exists:
ALTER TABLE orders
    ADD CONSTRAINT fk_orders_store
    FOREIGN KEY (store_id) REFERENCES stores (store_id);

CREATE TABLE order_items (
    order_item_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id        BIGINT NOT NULL REFERENCES orders (order_id),
    product_id      BIGINT NOT NULL REFERENCES products (product_id),
    quantity        INT NOT NULL CHECK (quantity > 0),
    unit_price      NUMERIC(12,2) NOT NULL CHECK (unit_price >= 0),
    discount_amount NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE payments (
    payment_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id          BIGINT NOT NULL REFERENCES orders (order_id),
    payment_method    TEXT NOT NULL,      -- card, upi, cod, wallet
    payment_status    TEXT NOT NULL,      -- success, failed, rejected, pending
    amount            NUMERIC(12,2) NOT NULL CHECK (amount >= 0),
    currency          CHAR(3) NOT NULL DEFAULT 'INR',
    payment_ts        TIMESTAMPTZ NOT NULL,
    gateway_reference TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE returns (
    return_id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_item_id     BIGINT NOT NULL REFERENCES order_items (order_item_id),
    quantity_returned INT NOT NULL CHECK (quantity_returned > 0),
    return_reason     TEXT,
    return_status     TEXT NOT NULL,      -- requested, approved, received, refunded, rejected
    refund_amount     NUMERIC(12,2) CHECK (refund_amount >= 0),
    return_ts         TIMESTAMPTZ NOT NULL,
    refund_ts         TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE inventory (
    warehouse_id      INT NOT NULL REFERENCES warehouses (warehouse_id),
    product_id        BIGINT NOT NULL REFERENCES products (product_id),
    quantity_on_hand  INT NOT NULL CHECK (quantity_on_hand >= 0),
    reorder_level     INT NOT NULL DEFAULT 10 CHECK (reorder_level >= 0),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (warehouse_id, product_id)
);

CREATE TABLE shipments (
    shipment_id       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id          BIGINT NOT NULL REFERENCES orders (order_id),
    warehouse_id      INT NOT NULL REFERENCES warehouses (warehouse_id),
    carrier           TEXT,
    tracking_number   TEXT,
    shipment_status   TEXT NOT NULL,      -- packed, shipped, delivered, lost
    shipped_ts        TIMESTAMPTZ,
    delivered_ts      TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);