-- Part A: unique customers that have an email (after cleaning)
WITH cleaned AS (
    SELECT customer_id,
           initcap(trim(first_name))        AS first_name,
           initcap(trim(last_name))         AS last_name,
           NULLIF(lower(trim(email)), '')   AS email,
           phone, city, country, signup_channel, created_at, updated_at
    FROM customers
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (
               PARTITION BY email
               ORDER BY created_at ASC, customer_id ASC
           ) AS rn
    FROM cleaned
    WHERE email IS NOT NULL
)
SELECT count(*) AS unique_customers_with_email
FROM ranked
WHERE rn = 1;

-- Part B: total clean customers (YOUR TURN: fill the two blanks)
-- Decision to document: is each customer without an email a separate person?
-- (write one sentence here explaining your choice)
WITH cleaned AS (
    SELECT customer_id,
           NULLIF(lower(trim(email)), '') AS email,
           created_at
    FROM customers
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (
               PARTITION BY email
               ORDER BY created_at ASC, customer_id ASC
           ) AS rn
    FROM cleaned
    WHERE email IS NOT NULL
)
SELECT (SELECT count(*) FROM ranked WHERE rn = 1)
     + (SELECT count(*) FROM cleaned WHERE email IS NULL) AS total_clean_customers;

-- Part C: time between consecutive orders per customer
SELECT customer_id, order_id, order_ts,
       order_ts - LAG(order_ts) OVER (
           PARTITION BY customer_id ORDER BY order_ts
       ) AS time_since_previous_order
FROM orders
ORDER BY customer_id, order_ts
LIMIT 20;

-- Part C2: customers with two or more orders
SELECT count(*) AS repeat_customers
FROM (
    SELECT customer_id
    FROM orders
    GROUP BY customer_id
    HAVING count(*) > 1
) t;