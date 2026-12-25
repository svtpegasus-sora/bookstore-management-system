"""Paging, and a limit on the number of SQL statements so that N+1 queries cannot come back."""
from datetime import date

import pytest
from sqlalchemy import event

from models import Order, OrderDetail, db


@pytest.fixture
def many_orders(app):
    with app.app_context():
        db.session.add_all([Order(OrderID=f"200-{n:03}", SaleDate=date(2024, 1, 1 + n % 28)) for n in range(60)])
        db.session.flush()
        db.session.add_all([OrderDetail(OrderID=f"200-{n:03}", ItemID="1", ISBN="I1", Quantity=1) for n in range(60)])
        db.session.commit()


@pytest.fixture
def statements(app):
    log = []

    def record(_connection, _cursor, sql, *_):
        log.append(sql)

    with app.app_context():
        engine = db.engine
    event.listen(engine, "before_cursor_execute", record)
    yield log
    event.remove(engine, "before_cursor_execute", record)


@pytest.mark.parametrize("query", ["", "&book_title=cotton", "&search=200"])
def test_pages_join_up_without_gaps_or_repeats(staff, many_orders, query):
    first = staff.get(f"/orders/search?per_page=7{query}").get_json()
    seen = []
    for page in range(1, first["total_pages"] + 1):
        result = staff.get(f"/orders/search?per_page=7&page={page}{query}").get_json()
        assert result["count"] == first["count"]
        seen += [(order["SaleDate"], order["OrderID"]) for order in result["orders"]]
    assert len(seen) == first["count"] >= 60
    assert seen == sorted(set(seen))

    beyond = staff.get(f"/orders/search?per_page=7&page=99{query}").get_json()
    assert (beyond["orders"], beyond["count"]) == ([], first["count"])


@pytest.mark.parametrize("path,limit", [
    ("/orders/search?per_page=50", 5),
    ("/orders/search?per_page=50&book_title=cotton", 5),
    ("/orders/by-isbn/I1?per_page=50", 5),
    ("/orders/107020-1", 4),
    ("/books", 3),
    ("/books/search?q=cotton", 3),
])
def test_number_of_sql_statements_does_not_grow_with_the_result(staff, many_orders, statements, path, limit):
    statements.clear()
    assert staff.get(path).status_code == 200
    assert len(statements) <= limit


def test_order_id_search_can_use_the_primary_key(staff):
    # A search that starts in the middle would need a full scan.
    assert staff.get("/orders/search?search=20-1").get_json()["count"] == 0
