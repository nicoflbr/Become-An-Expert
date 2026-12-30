-- name: paid_per_customer
SELECT c.name, count(o.id) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id AND o.paid = 1
GROUP BY c.id ORDER BY c.id;

-- name: revenue
SELECT sum(amount) FROM orders;
