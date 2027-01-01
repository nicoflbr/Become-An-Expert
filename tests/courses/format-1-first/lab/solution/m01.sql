-- name: no_phone
SELECT name FROM customers WHERE phone IS NULL ORDER BY id;

-- name: phone_share
SELECT count(*), count(phone) FROM customers;

-- name: never_ordered
SELECT name FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) ORDER BY id;
