"""Fill a separate database with a large, repeatable data set.

    DB_NAME=bookstore_bench python -m benchmarks.generate_data

Values come from CRC32 of a row number, so every run gives the same rows. A few editions sell far
more than the rest, like in a real shop. Order IDs look like the real ones: <day number>-<sequence>.
"""
import time

from sqlalchemy import create_engine

from config import Config
from init_db import init_db

AUTHORS, BOOKS, EDITIONS = 2_000, 5_000, 10_000
ORDERS, DAYS = 1_000_000, 1_825

LAST_NAMES = "Smith Jones Wolff Danticat Garcia Nguyen Okafor Tanaka Rossi Novak Silva Kim Haddad Larsen Dubois Petrov Khan Moreau Lopez Stackhouse".split()
ADJECTIVES = "Silent Golden Broken Hidden Crimson Endless Wild Frozen Bitter Quiet".split()
NOUNS = "River Garden Empire Letters Harbor Winter Orchard Mirror Bridge Ocean Forest Lantern Compass Shadow Thunder Meadow Falcon Island Tower Voyage".split()


def pick(words, seed):
    options = ", ".join(f"'{word}'" for word in words)
    return f"ELT(1 + CRC32(CONCAT('{seed}', n)) % {len(words)}, {options})"


# u is spread evenly over 0..1; the cube makes low numbers much more likely
def popular_isbn(seed):
    return f"CONCAT('ISBN-', LPAD(1 + FLOOR(POW(CRC32(CONCAT('{seed}', n)) / 4294967296, 3) * {EDITIONS}), 6, '0'))"


ORDER_ID = f"CONCAT(107020 + (n - 1) % {DAYS}, '-', 1 + (n - 1) DIV {DAYS})"


def item(seed, item_id):
    return (f"SELECT {ORDER_ID}, '{item_id}', {popular_isbn(seed)}, 1 + CRC32(CONCAT('q{seed}', n)) % 5 "
            f"FROM bench_numbers WHERE n <= {ORDERS}")


STATEMENTS = [
    "DROP TABLE IF EXISTS bench_numbers",
    "CREATE TABLE bench_numbers (n INT PRIMARY KEY)",
    "SET SESSION cte_max_recursion_depth = 1001",
    "INSERT INTO bench_numbers WITH RECURSIVE k AS (SELECT 0 AS i UNION ALL SELECT i + 1 FROM k WHERE i < 999) "
    f"SELECT a.i * 1000 + b.i + 1 FROM k a JOIN k b WHERE a.i * 1000 + b.i < {ORDERS}",
    "INSERT INTO publisher (PubID, PublishingHouse) VALUES ('P1', 'Bench House')",
    f"INSERT INTO author (AuthID, FirstName, LastName) SELECT CONCAT('A', n), CONCAT('First', n), "
    f"{pick(LAST_NAMES, 'l')} FROM bench_numbers WHERE n <= {AUTHORS}",
    f"INSERT INTO book (BookID, Title, AuthID) SELECT CONCAT('B', n), CONCAT('The ', {pick(ADJECTIVES, 'a')}, ' ', "
    f"{pick(NOUNS, 'n')}, ' ', n), CONCAT('A', 1 + n % {AUTHORS}) FROM bench_numbers WHERE n <= {BOOKS}",
    f"INSERT INTO edition (ISBN, BookID, Formatt, PubID, Price) SELECT CONCAT('ISBN-', LPAD(n, 6, '0')), "
    f"CONCAT('B', 1 + n % {BOOKS}), IF(n % 2, 'Hardcover', 'Paperback'), 'P1', 5 + CRC32(n) % 3000 / 100 "
    f"FROM bench_numbers WHERE n <= {EDITIONS}",
    f"INSERT INTO orders (OrderID, SaleDate) SELECT {ORDER_ID}, DATE_ADD('2020-01-01', INTERVAL (n - 1) % {DAYS} DAY) "
    f"FROM bench_numbers WHERE n <= {ORDERS}",
    "INSERT INTO orderdetails (OrderID, ItemID, ISBN, Quantity) " + item("x", "1"),
    "INSERT INTO orderdetails (OrderID, ItemID, ISBN, Quantity) " + item("y", "2") + " AND n % 2 = 0",
    "DROP TABLE bench_numbers",
    "ANALYZE TABLE author, book, edition, orders, orderdetails",
]


def generate():
    init_db()
    engine = create_engine(Config.SQLALCHEMY_DATABASE_URI, isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        if connection.exec_driver_sql("SELECT EXISTS (SELECT 1 FROM orders)").scalar():
            raise SystemExit("This database already has orders. Use an empty one.")
        for statement in STATEMENTS:
            start = time.perf_counter()
            connection.exec_driver_sql(statement.replace("%", "%%"))
            print(f"{time.perf_counter() - start:7.1f} s  {statement[:70]}", flush=True)


if __name__ == "__main__":
    generate()
