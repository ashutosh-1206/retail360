# Retail360 Architecture

Retail360 uses a medallion architecture: data moves through three layers,
and each layer improves quality while keeping the previous layer intact.

## Bronze

Bronze stores raw data exactly as it arrives from the source systems, with
no business cleaning. We only add audit columns such as `ingestion_ts`,
`source_file` and `batch_id`. Keeping the original data means we can replay
and rebuild later layers if a transformation bug is found.

Example: `bronze.orders` holds every order record from the e-commerce
system as received, including duplicates, null values and late-arriving
updates.

## Silver

Silver holds cleaned, validated and standardised data. Here we remove
duplicates, enforce correct data types, standardise values (for example
status codes and dates), and apply data quality rules. Records that fail
validation are not dropped silently; they are written to a quarantine
table with the reason for rejection, so they can be investigated.

Example: `silver.orders` has one row per order with valid dates and
amounts, while invalid rows (such as a negative order total) go to
`quarantine.orders`.

## Gold

Gold contains business-ready tables built for reporting and analytics.
Data is joined, aggregated and modelled as facts and dimensions, so
analysts and dashboards can answer business questions without cleaning or
joining raw data themselves. Its main users are business analysts,
managers and Power BI dashboards.

Example: `gold.kpi_daily_net_revenue` shows daily revenue after refunds
and returns, and `gold.fact_sales` and `gold.dim_product` support product
and customer analysis.