CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, phone TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, amount INTEGER, paid INTEGER);
CREATE TABLE notes (order_id INTEGER, text TEXT);
INSERT INTO customers VALUES (1, 'Ada', '555-1'), (2, 'Ben', NULL), (3, 'Cleo', '555-3'), (4, 'Dan', NULL);
INSERT INTO orders VALUES (1, 1, 100, 1), (2, 1, 50, 0), (3, 2, 70, 0), (4, NULL, 50, 1);
INSERT INTO notes VALUES (1, 'gift'), (1, 'express'), (3, 'call first');
