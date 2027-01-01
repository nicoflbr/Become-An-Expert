-- name: paid_per_customer
SELECT c.name, count(o.id) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
WHERE o.paid = 1 GROUP BY c.id ORDER BY c.id;

-- name: revenue
SELECT sum(o.amount) FROM orders o LEFT JOIN notes n ON n.order_id = o.id;
