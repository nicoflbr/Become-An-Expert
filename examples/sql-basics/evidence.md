# Evidence

Every claim this course teaches, with its proof. `!` marks a risky claim, it needs two independent proofs. Commands run in `lab`.

| Module | Claim | Evidence | Wording or result | Checked |
|---|---|---|---|---|
| M01 | `IS` compares like `=`, but also works with NULL | [SQLite, expressions](https://www.sqlite.org/lang_expr.html) | work like = and != except when one or both of the operands are NULL | 2026-12-30 |
| M01 | `count(x)` counts only existing values | [SQLite, aggregates](https://www.sqlite.org/lang_aggfunc.html) | number of times that X is not NULL in a group | 2026-12-30 |
| M01 | `count(*)` counts all rows | [SQLite, aggregates](https://www.sqlite.org/lang_aggfunc.html) | returns the total number of rows in the group | 2026-12-30 |
| M01 | A row whose condition is NULL is dropped by `WHERE` | [SQLite, SELECT](https://www.sqlite.org/lang_select.html) | if the WHERE clause evaluates to either false or NULL | 2026-12-30 |
| M01 | ! `NOT IN` gives NULL, not true, if the list holds a NULL and no match | [PostgreSQL, NOT IN](https://www.postgresql.org/docs/current/functions-comparisons.html), `SELECT 3 NOT IN (1, 2, NULL)` | the result of the NOT IN construct will be null, not true<br>NULL | 2026-12-30 |
| M01 | `x = NULL` is never true, not even for `x` NULL | `SELECT NULL = NULL` | NULL | 2026-12-30 |
| M01 | `NOT EXISTS` finds the customers without orders although the list holds a NULL | `SELECT name FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id)` | Cleo, Dan | 2026-12-30 |
| M01 | `NOT IN` does too, once the NULLs are filtered out | `SELECT name FROM customers WHERE id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL)` | Cleo, Dan | 2026-12-30 |
| M01 | The solutions return the right rows | `LAB_SOLUTION=1 python -m unittest test_m01` | OK | 2026-12-30 |
| M02 | `LEFT JOIN` keeps left rows without a match | [SQLite, SELECT](https://www.sqlite.org/lang_select.html) | an extra row is added to the output for each row in the original left-hand | 2026-12-30 |
| M02 | The added rows hold NULL on the right | [SQLite, SELECT](https://www.sqlite.org/lang_select.html) | The added rows contain NULL values in the columns | 2026-12-30 |
| M02 | A condition on the right table acts differently in `ON` and `WHERE` | [SQLite, SELECT](https://www.sqlite.org/lang_select.html) | added after ON clause processing but before WHERE clause processing | 2026-12-30 |
| M02 | Several matches repeat the left row, one row per combination | [SQLite, SELECT](https://www.sqlite.org/lang_select.html) | combining each unique combination of a row from the left-hand | 2026-12-30 |
| M02 | A condition on the right table in `WHERE` removes the added NULL rows | `SELECT DISTINCT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.paid = 1` | Ada | 2026-12-30 |
| M02 | `WHERE o.id IS NULL` keeps only the added rows | `SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL` | Cleo, Dan | 2026-12-30 |
| M02 | Aggregating the notes first gives the right total | `SELECT sum(o.amount) FROM orders o LEFT JOIN (SELECT order_id, count(*) FROM notes GROUP BY order_id) n ON n.order_id = o.id` | 270 | 2026-12-30 |
| M02 | `DISTINCT` in an aggregate drops equal values, so equal amounts of different orders count once | [SQLite, aggregates](https://www.sqlite.org/lang_aggfunc.html), `SELECT sum(DISTINCT amount), sum(amount) FROM orders` | duplicate elements are filtered before being passed into the aggregate function<br>220, 270 | 2026-12-30 |
| M02 | The solutions return the right rows | `LAB_SOLUTION=1 python -m unittest test_m02` | OK | 2026-12-30 |

<!-- course:second-check 2026-12-30 M01-M02 open=0 -->
Second check: 2026-12-30, M01 to M02, fresh reader, 12 rows, all findings settled. The 6 new rows were read again by another fresh reader, no findings.
