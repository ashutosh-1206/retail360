"""Export each source table to a timestamped CSV file (a simulated landing zone)."""
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv()

TABLES = [
    "stores", "warehouses", "customers", "products", "orders",
    "order_items", "payments", "returns", "inventory", "shipments",
]
OUT = Path("landing")


def main() -> None:
    batch = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with psycopg.connect() as conn, conn.cursor() as cur:
        for table in TABLES:
            folder = OUT / table
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"{table}_{batch}.csv"
            with cur.copy(f"COPY {table} TO STDOUT WITH (FORMAT CSV, HEADER)") as copy:
                with open(path, "wb") as f:
                    for chunk in copy:
                        f.write(chunk)
            print(f"{table:12s} -> {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()