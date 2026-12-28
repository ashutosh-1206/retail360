-- Part A: customers that are duplicates by normalised email
WITH ranked AS (
    SELECT customer_id, email, updated_at,
           ROW_NUMBER() OVER (
               PARTITION BY lower(email)
               ORDER BY updated_at DESC
           ) AS rn
    FROM customers
    WHERE email IS NOT NULL AND email <> ''
)
SELECT count(*) AS rows_to_remove
FROM ranked
WHERE rn > 1;


-- Part B: duplicate payment rows (same payment event delivered twice)
WITH ranked AS (
    SELECT payment_id, gateway_reference,
           ROW_NUMBER() OVER (
               PARTITION BY gateway_reference
               ORDER BY payment_id
           ) AS rn
    FROM payments
    WHERE gateway_reference IS NOT NULL
)
SELECT count(*) AS rows_to_remove
FROM ranked
WHERE rn > 1;

-- Cross-check: same answer via GROUP BY, no window function
SELECT sum(copies - 1) AS surplus_rows
FROM (
    SELECT gateway_reference, count(*) AS copies
    FROM payments
    WHERE gateway_reference IS NOT NULL
    GROUP BY gateway_reference
    HAVING count(*) > 1
) t;

-- Part C: orders with more than one successful payment row
SELECT count(*) AS orders_with_multiple_success
FROM (
    SELECT order_id
    FROM payments
    WHERE payment_status = 'success'
    GROUP BY order_id
    HAVING count(*) > 1
) t;