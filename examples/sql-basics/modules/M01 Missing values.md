# M01 Missing values

**Stage 1 | local, free** | builds on nothing

<!-- course:goal -->
**Afterwards you can** find rows that a filter silently drops. **Why:** nothing fails, no error appears, the report is simply wrong.

```mermaid
flowchart LR
  A[Row] --> B{Condition}
  B -- true --> C[kept]
  B -- false --> D[dropped]
  B -- NULL --> D
```

<!-- course:practice -->
## Build

In `lab/m01.sql` three queries are wrong. Predict what each returns, then repair it.

```
python -m unittest test_m01
```

- [ ] `no_phone`: customers without a phone number
- [ ] `phone_share`: how many customers there are, and how many of them have a phone number
- [ ] `never_ordered`: customers without any order. The table `orders` also holds an order without a customer.

## Break

- [ ] Delete the order without a customer. Why does the original `never_ordered` suddenly work?

## Explain

- [ ] Tell a colleague why `x = NULL` is never true, not even when `x` is NULL.

<!-- course:reveal -->
## Cheat sheet, only after the exercise

| Question | Write |
|---|---|
| Is it missing? | `x IS NULL` |
| Count rows | `count(*)` |
| Count existing values | `count(x)` |
| Not in a list that may hold NULL | `NOT EXISTS`, or filter the NULLs out |

<!-- course:pass -->
## Passed when

- you predict the result of three new queries with NULL correctly,
- you explain why `NOT IN` returns nothing when the list holds a NULL and no match.

<!-- course:sources -->
## Sources

- [SQLite: expressions, IS and the matrix for IN](https://www.sqlite.org/lang_expr.html) (checked 2026-12-30)
- [SQLite: aggregate functions, count](https://www.sqlite.org/lang_aggfunc.html) (checked 2026-12-30)
