-- name: no_phone
SELECT name FROM customers WHERE phone = NULL ORDER BY id;

-- name: phone_share
SELECT count(*), count(*) FROM customers;

-- name: never_ordered
SELECT name FROM customers WHERE id NOT IN (SELECT customer_id FROM orders) ORDER BY id;
