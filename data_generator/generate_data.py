"""Generate clean baseline data for the Retail360 source database."""
import argparse
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import psycopg
from dotenv import load_dotenv
from faker import Faker

load_dotenv()  # makes PGHOST, PGUSER, ... visible; psycopg reads them itself

SEED = 42
random.seed(SEED)
Faker.seed(SEED)
fake = Faker("en_IN")

NOW = datetime.now(timezone.utc)

N_STORES = 5
N_WAREHOUSES = 3
N_PRODUCTS = 200
N_CUSTOMERS = 2000
N_ORDERS = 10000

CATEGORIES = ["Electronics", "Clothing", "Home", "Beauty", "Sports", "Books"]
BRANDS = ["Acme", "Nova", "Zenith", "Orbit", "Pioneer"]
PAYMENT_METHODS = ["card", "upi", "cod", "wallet"]
CARRIERS = ["BlueDart", "Delhivery", "DTDC", "EcomExpress"]
RETURN_REASONS = ["damaged", "wrong item", "size issue", "changed mind", "defective"]


def money(value) -> Decimal:
    """Round to 2 decimals as an exact Decimal (never store money as float)."""
    return Decimal(str(round(float(value), 2)))


def random_ts(days_ago_max: int, days_ago_min: int = 0) -> datetime:
    seconds = random.randint(days_ago_min * 86400, days_ago_max * 86400)
    return NOW - timedelta(seconds=seconds)


def reset(cur) -> None:
    cur.execute(
        "TRUNCATE TABLE returns, shipments, payments, order_items, orders, "
        "inventory, products, customers, warehouses, stores "
        "RESTART IDENTITY CASCADE"
    )


def load_stores(cur) -> list[int]:
    ids = []
    for i in range(N_STORES):
        cur.execute(
            "INSERT INTO stores (store_name, city, country) "
            "VALUES (%s, %s, 'India') RETURNING store_id",
            (f"Retail360 Store {i + 1}", fake.city()),
        )
        ids.append(cur.fetchone()[0])
    return ids


def load_warehouses(cur) -> list[int]:
    ids = []
    for i in range(N_WAREHOUSES):
        cur.execute(
            "INSERT INTO warehouses (warehouse_name, city, country) "
            "VALUES (%s, %s, 'India') RETURNING warehouse_id",
            (f"Warehouse {i + 1}", fake.city()),
        )
        ids.append(cur.fetchone()[0])
    return ids


def load_products(cur) -> list[tuple[int, Decimal]]:
    products = []
    for i in range(1, N_PRODUCTS + 1):
        price = money(random.uniform(199, 19999))
        cost = money(float(price) * random.uniform(0.5, 0.8))
        created = random_ts(730, 366)
        cur.execute(
            "INSERT INTO products (sku, product_name, category, brand, unit_price, "
            "cost_price, created_at, updated_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING product_id",
            (f"SKU-{i:05d}", fake.catch_phrase(), random.choice(CATEGORIES),
             random.choice(BRANDS), price, cost, created, created),
        )
        products.append((cur.fetchone()[0], price))
    return products


def load_customers(cur) -> list[int]:
    ids = []
    for _ in range(N_CUSTOMERS):
        created = random_ts(730, 30)
        cur.execute(
            "INSERT INTO customers (first_name, last_name, email, phone, city, "
            "country, signup_channel, created_at, updated_at) "
            "VALUES (%s, %s, %s, %s, %s, 'India', %s, %s, %s) RETURNING customer_id",
            (fake.first_name(), fake.last_name(), fake.email(), fake.phone_number(),
             fake.city(), random.choice(["ecommerce", "store"]), created, created),
        )
        ids.append(cur.fetchone()[0])
    return ids


def load_inventory(cur, warehouse_ids, products) -> int:
    rows = 0
    for wid in warehouse_ids:
        for pid, _ in products:
            cur.execute(
                "INSERT INTO inventory (warehouse_id, product_id, quantity_on_hand, "
                "reorder_level) VALUES (%s, %s, %s, 20)",
                (wid, pid, random.randint(0, 500)),
            )
            rows += 1
    return rows


def insert_payment(cur, order_id, status, amount, ts) -> None:
    cur.execute(
        "INSERT INTO payments (order_id, payment_method, payment_status, amount, "
        "payment_ts, gateway_reference, created_at, updated_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (order_id, random.choice(PAYMENT_METHODS), status, amount, ts,
         fake.bothify(text="GW-########"), ts, ts),
    )


def load_orders(cur, customer_ids, products, store_ids, warehouse_ids) -> dict:
    counts = {"orders": 0, "order_items": 0, "payments": 0,
              "shipments": 0, "returns": 0}

    for _ in range(N_ORDERS):
        customer_id = random.choice(customer_ids)
        channel = random.choices(["ecommerce", "store"], weights=[60, 40])[0]
        store_id = random.choice(store_ids) if channel == "store" else None
        order_ts = random_ts(365, 1)
        age_days = (NOW - order_ts).days

        # Build the order lines first, so the header total matches the items.
        lines = []
        for product_id, price in random.sample(products, random.randint(1, 4)):
            qty = random.randint(1, 3)
            discount = money(float(price) * qty * random.choice([0, 0, 0, 0.05, 0.10]))
            lines.append((product_id, qty, price, discount))
        total = sum(q * p - d for _, q, p, d in lines)

        outcome = random.choices(["ok", "retry", "failed"], weights=[92, 5, 3])[0]
        if outcome == "failed":
            status = "cancelled"
        elif age_days > 10:
            status = "delivered"
        elif age_days > 3:
            status = "shipped"
        else:
            status = "placed"

        cur.execute(
            "INSERT INTO orders (customer_id, channel, store_id, order_status, "
            "order_ts, total_amount, created_at, updated_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING order_id",
            (customer_id, channel, store_id, status, order_ts, total,
             order_ts, order_ts),
        )
        order_id = cur.fetchone()[0]
        counts["orders"] += 1

        item_rows = []  # (order_item_id, qty, price)
        for product_id, qty, price, discount in lines:
            cur.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price, "
                "discount_amount, created_at, updated_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING order_item_id",
                (order_id, product_id, qty, price, discount, order_ts, order_ts),
            )
            item_rows.append((cur.fetchone()[0], qty, price))
            counts["order_items"] += 1

        pay_ts = order_ts + timedelta(minutes=random.randint(1, 30))
        if outcome == "failed":
            insert_payment(cur, order_id, "failed", total, pay_ts)
            counts["payments"] += 1
        elif outcome == "retry":
            insert_payment(cur, order_id, "failed", total, pay_ts)
            insert_payment(cur, order_id, "success", total, pay_ts + timedelta(minutes=2))
            counts["payments"] += 2
        else:
            insert_payment(cur, order_id, "success", total, pay_ts)
            counts["payments"] += 1

        if status in ("shipped", "delivered"):
            shipped_ts = order_ts + timedelta(days=random.randint(1, 2))
            delivered_ts = (shipped_ts + timedelta(days=random.randint(2, 6))
                            if status == "delivered" else None)
            cur.execute(
                "INSERT INTO shipments (order_id, warehouse_id, carrier, "
                "tracking_number, shipment_status, shipped_ts, delivered_ts, "
                "created_at, updated_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (order_id, random.choice(warehouse_ids), random.choice(CARRIERS),
                 fake.bothify(text="TRK##########"), status, shipped_ts,
                 delivered_ts, order_ts, order_ts),
            )
            counts["shipments"] += 1

            if status == "delivered":
                for item_id, qty, price in item_rows:
                    if random.random() >= 0.08:
                        continue
                    returned_qty = random.randint(1, qty)
                    return_ts = delivered_ts + timedelta(days=random.randint(1, 10))
                    if return_ts > NOW:
                        continue
                    refund_ts = return_ts + timedelta(days=2)
                    refunded = refund_ts <= NOW
                    cur.execute(
                        "INSERT INTO returns (order_item_id, quantity_returned, "
                        "return_reason, return_status, refund_amount, return_ts, "
                        "refund_ts, created_at, updated_at) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                        (item_id, returned_qty, random.choice(RETURN_REASONS),
                         "refunded" if refunded else "approved",
                         price * returned_qty if refunded else None,
                         return_ts, refund_ts if refunded else None,
                         return_ts, return_ts),
                    )
                    counts["returns"] += 1
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Retail360 source data")
    parser.add_argument("--reset", action="store_true",
                        help="truncate all tables before generating")
    args = parser.parse_args()

    with psycopg.connect() as conn:  # commits on success, rolls back on error
        with conn.cursor() as cur:
            if args.reset:
                reset(cur)
            store_ids = load_stores(cur)
            warehouse_ids = load_warehouses(cur)
            products = load_products(cur)
            customer_ids = load_customers(cur)
            inv_rows = load_inventory(cur, warehouse_ids, products)
            counts = load_orders(cur, customer_ids, products, store_ids, warehouse_ids)

    print(f"stores={len(store_ids)} warehouses={len(warehouse_ids)} "
          f"products={len(products)} customers={len(customer_ids)} "
          f"inventory={inv_rows}")
    print(counts)


if __name__ == "__main__":
    main()