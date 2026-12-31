# M02 Joins that lie

**Stage 1 | local, free** | builds on [M01 Missing values](<M01 Missing values.md>)

<!-- course:goal -->
**Afterwards you can** join tables without losing or doubling rows. **Why:** a wrong join changes totals, and totals end up in decisions.

<!-- course:practice -->
## Build

In `lab/m02.sql` two queries are wrong. Write down how many rows you expect first.

```
python -m unittest test_m02
```

- [ ] `paid_per_customer`: every customer with the number of paid orders, also those with 0
- [ ] `revenue`: the sum of all order amounts. Orders can have several notes.

## Break

- [ ] Add a third note to an order. Which of your queries changes, and should it?

## Explain

- [ ] Decision note: you need totals per customer from three tables. Problem, choice, alternative, drawback of your choice.

<!-- course:reveal -->
## Cheat sheet, only after the exercise

- `LEFT JOIN` keeps every row on the left. To keep rows without a match, put a condition like `o.paid = 1` in `ON`: in `WHERE` it removes the added NULL rows again. `WHERE o.id IS NULL` does the opposite and keeps only them.
- A join to a table with several matches repeats the left row. Aggregate first, or do not join what you do not need. `sum(DISTINCT amount)` is no repair: it also drops different orders with the same amount.

<!-- course:pass -->
## Passed when

- [ ] you predict the row count of a new join before running it,
- [ ] you find a planted join fault within 15 minutes,
- [ ] you defend your decision note against two questions.

<!-- course:sources -->
## Sources

- [SQLite: SELECT, joins and WHERE](https://www.sqlite.org/lang_select.html) (checked 2026-12-30)
- [SQLite: aggregate functions, DISTINCT](https://www.sqlite.org/lang_aggfunc.html) (checked 2026-12-30)
