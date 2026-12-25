# Query performance

Measured on 1,000,000 orders and 1,500,000 order lines.

## Results

Median time of a whole API request, and the number of SQL statements it runs.
"Before" is the original code and schema, "after" is this version.

| Request | Before | After | SQL before | SQL after |
|---|---:|---:|---:|---:|
| First page, no filter | 457 ms | 27 ms | 87 | 5 |
| Last page, no filter | 536 ms | 33 ms | 82 | 5 |
| Orders of one month | 34 ms | 9 ms | 87 | 5 |
| One full order ID | 1,459 ms ¹ | 6 ms | 82 | 5 |
| Start of an order ID | 1,053 ms | 6 ms | 87 | 5 |
| Title, one book | 444 ms | 13 ms | 32 | 4 |
| Title that does not exist | 4,276 ms | 16 ms | 2 | 3 |
| Title, common word (66,468 orders) | 197 ms | 195 ms | 87 | 4 |
| Author (59,560 orders) | 182 ms | 182 ms | 72 | 4 |
| Author and one month | 129 ms | 63 ms | 91 | 4 |
| Orders of the best-selling ISBN | 207 ms | 183 ms | 52 | 4 |
| Sales report of the best-selling book | 401 ms | 172 ms | 3 | 3 |
| Monthly summary of one year | 703 ms ² | 593 ms | 1 | 2 |

¹ And wrong: it returned 50,479 orders instead of 11.
² And wrong: it counted order lines as orders.

Two searches did not get faster. A word that matches 66,000 orders still has to look at all of them to count
them. The next step there would be to stop showing an exact count.

## What changed

**Order ID search: prefix match on the primary key instead of the ngram full-text index.**
The full-text index was slower than no index at all, and matched the wrong orders:

| `107500-25`, count only | Time | Orders found |
|---|---:|---:|
| Full-text, as in the original | 549 ms | 50,479 |
| Full-text, exact phrase | 486 ms | 11 |
| No index: `LIKE '%107500-25%'` | 151 ms | 11 |
| Primary key: `LIKE '107500-25%'` | 0.2 ms | 11 |

An ngram index cuts the ID into pairs of characters. Nearly every ID contains `10` or `07`, so each pair
matches a large share of the table. The price of the prefix match: a search must start at the beginning of the ID.

**Title and author search: `EXISTS` instead of `JOIN` + `DISTINCT` + `LIMIT`.**
MySQL expected matches to be common, so it walked all orders by date and stopped after 10 hits.
Without 10 hits it never stops early. From `EXPLAIN ANALYZE` for a title that does not exist:

```
Before  Covering index scan on orders using idx_orders_saledate         rows=1e+6  loops=1
        Index lookup on orderdetails using PRIMARY                      rows=1.5   loops=1e+6
        Single-row index lookup on edition using PRIMARY                rows=1     loops=1.5e+6
        Single-row index lookup on book using PRIMARY                   rows=1     loops=1.5e+6

After   Covering index range scan on edition using idx_edition_bookid   rows=10000 loops=1
        Single-row index lookup on book using PRIMARY                   rows=1     loops=10000
        Covering index lookup on orderdetails                           (never reached)
```

**Count and page in one pass** for these searches, with `COUNT(*) OVER ()`. A first version with a separate count
made common words slower (197 → 417 ms), because both queries looked at every matching line.

**N+1 removed.** Each order loaded its lines, editions, books, authors and info one by one.
`tests/test_queries.py` limits the number of statements so that this cannot come back.

**Late pages are read from the other end.** With `OFFSET 999990` MySQL reads and drops 999,990 rows (81 ms).
The same page sorted the other way needs 10 (0.2 ms). The slowest page is now the middle one.

## Indexes

| Index | Verdict | Why |
|---|---|---|
| `orders (SaleDate, OrderID)` | Kept | Date filters, sort order and summary. Covers the whole table |
| `orderdetails (ISBN, Quantity)` | **New**, replaces `(ISBN)` | Sales per ISBN without reading the table: 403 → 168 ms |
| `edition (BookID)` | Kept | Title and author search |
| `book (AuthID)`, `info (SeriesID)`, `ratings (BookID)` | Kept | Foreign keys need them |
| `orders (SaleDate)` | Dropped | InnoDB adds the primary key to every index, so it equals `(SaleDate, OrderID)` |
| `orderdetails (OrderID)` | Dropped | Start of the primary key |
| `edition (ISBN)`, `info (BookID)`, `checkouts (BookID)` | Dropped | Copy or start of the primary key |
| `orders` full-text ngram | Dropped | See above |
| `LOWER(Title)`, `LOWER(FirstName)`, `LOWER(LastName)`, `book (Title, AuthID)` | Dropped | `LIKE '%text%'` cannot use a B-tree index, and the collation already ignores case |
| `ratings (ReviewerID)`, `users (role)` | Dropped | No query filters on them |

The copies were found with `sys.schema_redundant_indexes`, the rest with `sys.schema_unused_indexes` and by reading
the queries. The dropped indexes of `orders` and `orderdetails` took about 115 MB, next to 217 MB of table data.

An existing database gets these changes from `backend/migrations/001_indexes_and_rules.sql`.

## Repeat the measurement

```bash
cd backend
DB_NAME=bookstore_bench python -m benchmarks.generate_data   # about 1 minute, uses about 600 MB
DB_NAME=bookstore_bench python -m benchmarks.measure plans.txt
```

`plans.txt` then has the `EXPLAIN ANALYZE` output of the slowest statement of each request.

Setup: MySQL 8.0.46, 2 GB buffer pool holding all data, 4 virtual CPUs, database and API on one machine, no
parallel load. "After" is the median of 5 requests, "before" of 2, each after a warm-up. The data is synthetic: sale
dates are spread evenly, and a few editions sell far more than the rest. Compare the ratios, not the exact numbers.
