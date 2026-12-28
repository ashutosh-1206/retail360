"""Inject realistic data quality problems into the Retail360 source database.

Run AFTER generate_data.py --reset. Running it twice stacks the mess, so
to start over, re-run generate_data.py --reset first.
"""
import psycopg
from dotenv import load_dotenv

load_dotenv()

STEPS = [
    # 1. Same person entered twice: different case, new customer_id
    ("duplicate customers", """
        INSERT INTO customers (first_name, last_name, email, phone, city, country,
                               signup_channel, created_at, updated_at)
        SELECT upper(first_name), last_name, upper(email), phone, city, country,
               signup_channel, created_at + interval '3 days',
               created_at + interval '3 days'
        FROM customers
        WHERE email IS NOT NULL AND random() < 0.03
    """),
    # 2. Missing values: NULL emails and blank-string emails
    ("null emails", "UPDATE customers SET email = NULL WHERE random() < 0.05"),
    ("blank emails",
     "UPDATE customers SET email = '' WHERE email IS NOT NULL AND random() < 0.02"),
    # 3. Inconsistent categorical values
    ("channel casing", "UPDATE orders SET channel = upper(channel) WHERE random() < 0.02"),
    ("status casing",
     "UPDATE orders SET order_status = initcap(order_status) WHERE random() < 0.02"),
    # 4. Payment amount that does not match the order
    ("payment amount mismatch", """
        UPDATE payments
        SET amount = amount - round((random() * 200)::numeric, 2)
        WHERE payment_status = 'success' AND amount > 200 AND random() < 0.02
    """),
    # 5. Duplicate payment events (same gateway_reference delivered twice)
    ("duplicate payment rows", """
        INSERT INTO payments (order_id, payment_method, payment_status, amount,
                              currency, payment_ts, gateway_reference,
                              created_at, updated_at)
        SELECT order_id, payment_method, payment_status, amount, currency,
               payment_ts, gateway_reference, created_at, updated_at
        FROM payments
        WHERE payment_status = 'success' AND random() < 0.01
    """),
    # 6. Late-arriving updates: records changed in the last 48 hours
    ("late order updates", """
        UPDATE orders
        SET updated_at = now() - (random() * interval '48 hours')
        WHERE order_status = 'delivered' AND random() < 0.03
    """),
    # 7. Impossible timestamps: delivered before it was shipped
    ("delivered before shipped", """
        UPDATE shipments
        SET delivered_ts = shipped_ts - interval '1 day'
        WHERE delivered_ts IS NOT NULL AND random() < 0.01
    """),
]


def main() -> None:
    with psycopg.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT setseed(0.42)")  # repeatable randomness
            for name, sql in STEPS:
                cur.execute(sql)
                print(f"{name:28s} rows affected: {cur.rowcount}")


if __name__ == "__main__":
    main()