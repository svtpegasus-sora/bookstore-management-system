"""Time the order endpoints on the data set of generate_data.py and explain the SQL they run.

    DB_NAME=bookstore_bench python -m benchmarks.measure [plans.txt]

Prints the median of 5 requests after a warm-up and the number of SQL statements per request.
With a file name, also writes EXPLAIN ANALYZE of the slowest statement of each scenario.
"""
import statistics
import sys
import time

from sqlalchemy import event

from app import create_app
from models import User, db

SCENARIOS = {
    "First page, no filter": "/orders/search?page=1",
    "Last page, no filter": "/orders/search?page=100000",
    "One month": "/orders/search?start_date=2023-03-01&end_date=2023-03-31",
    "One full order ID": "/orders/search?search=107500-25",
    "Start of an order ID": "/orders/search?search=107500",
    "Title, common word": "/orders/search?book_title=river",
    "Title, one book": "/orders/search?book_title=winter%204444",
    "Title, no match": "/orders/search?book_title=nothing",
    "Author": "/orders/search?author_last_name=wolff",
    "Author and one month": "/orders/search?author_last_name=wolff&start_date=2023-03-01&end_date=2023-03-31",
    "Orders of the best-selling ISBN": "/orders/by-isbn/ISBN-000001",
    "Sales of the best-selling book": "/orders/books-sold/B2",
    "Summary of one year": "/orders/summary?start_date=2023-01-01&end_date=2023-12-31",
}
REPEAT = 5


def main():
    app = create_app()
    plans = open(sys.argv[1], "w", encoding="utf-8") if len(sys.argv) > 1 else None
    with app.app_context():
        if not User.query.filter_by(username="bench").first():
            db.session.add(User("bench", "bench@example.com", "bench-only-password"))
            db.session.commit()
        statements = []

        @event.listens_for(db.engine, "before_cursor_execute")
        def start(_connection, _cursor, _sql, _parameters, context, _many):
            context.started = time.perf_counter()

        @event.listens_for(db.engine, "after_cursor_execute")
        def stop(_connection, _cursor, sql, parameters, context, _many):
            statements.append((time.perf_counter() - context.started, sql, parameters))

    client = app.test_client()
    client.post("/api/v1/auth/login", json={"username": "bench", "password": "bench-only-password"})

    print(f"{'Scenario':34}{'median ms':>10}{'SQL':>5}{'results':>9}")
    for name, path in SCENARIOS.items():
        times = []
        for _ in range(REPEAT + 1):
            statements.clear()
            started = time.perf_counter()
            response = client.get("/api/v1" + path)
            times.append((time.perf_counter() - started) * 1000)
            assert response.status_code == 200, (name, response.get_json())
        print(f"{name:34}{statistics.median(times[1:]):10.1f}{len(statements):5}"
              f"{response.get_json().get('count', '-'):>9}", flush=True)
        if plans:
            _, sql, parameters = max(statements, key=lambda entry: entry[0])
            with app.app_context():
                plan = db.session.connection().exec_driver_sql("EXPLAIN ANALYZE " + sql, parameters).scalar()
            print(f"## {name}\n\n{sql}\n{parameters}\n\n{plan}\n", file=plans)


if __name__ == "__main__":
    main()
