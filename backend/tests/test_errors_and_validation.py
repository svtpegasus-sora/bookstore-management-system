import pytest


def ids(response):
    return [order["OrderID"] for order in response.get_json()["orders"]]


# --- error handling ---------------------------------------------------------

def test_unknown_url_is_404_json(anon):
    response = anon.get("/nope")
    assert response.status_code == 404
    assert response.get_json()["message"]


def test_wrong_method_is_405_and_keeps_allow_header(anon):
    response = anon.delete("/auth/login")
    assert response.status_code == 405
    assert "POST" in response.headers["Allow"]


def test_server_error_does_not_leak_details(app, staff, monkeypatch):
    from models import Order
    monkeypatch.setattr(Order, "to_dict", lambda self: 1 / 0)
    response = staff.get("/orders/107020-1")
    assert response.status_code == 500
    assert "division" not in response.get_data(as_text=True)


def test_duplicate_order_does_not_leak_sql(admin):
    response = admin.post("/orders", {"OrderID": "107020-1"})
    assert response.status_code == 409
    assert "INSERT" not in response.get_data(as_text=True)


# --- orders: input ----------------------------------------------------------

@pytest.mark.parametrize("change", [
    {"OrderID": ""}, {"OrderID": 5}, {"OrderID": "x" * 31},
    {"SaleDate": "2023-99-99"}, {"SaleDate": "yesterday"}, {"SaleDate": 20230101},
    {"items": "I1"}, {"items": []}, {"items": ["I1"]}, {"items": [{"Quantity": 1}]},
    {"items": [{"ISBN": "I1", "Quantity": -5}]}, {"items": [{"ISBN": "I1", "Quantity": 0}]},
    {"items": [{"ISBN": "I1", "Quantity": 1.5}]}, {"items": [{"ISBN": "I1", "Quantity": "2"}]},
    {"items": [{"ISBN": "I1", "Quantity": True}]}, {"items": [{"ISBN": "I1", "Quantity": None}]},
    {"items": [{"ISBN": "I1", "Quantity": 10 ** 12}]},
], ids=str)
def test_invalid_order_is_rejected_and_not_saved(admin, change):
    body = {"OrderID": "N-1", "SaleDate": "2023-01-01", "items": [{"ISBN": "I1", "Quantity": 1}], **change}
    assert admin.post("/orders", body).status_code in (400, 422)
    assert admin.get("/orders").get_json()["count"] == 3
    if "OrderID" not in change:
        assert admin.put("/orders/107020-1", body).status_code in (400, 422)
        assert len(admin.get("/orders/107020-1").get_json()["order"]["OrderDetails"]) == 2


def test_unknown_isbn_is_400(admin):
    body = {"OrderID": "N-1", "items": [{"ISBN": "nope", "Quantity": 1}]}
    assert admin.post("/orders", body).status_code == 400
    assert admin.put("/orders/107020-1", body).status_code == 400


def test_update_without_items_keeps_the_items(admin):
    assert admin.put("/orders/107020-1", {"SaleDate": "2023-01-15"}).status_code == 200
    order = admin.get("/orders/107020-1").get_json()["order"]
    assert order["SaleDate"] == "2023-01-15"
    assert len(order["OrderDetails"]) == 2


# --- orders: search ---------------------------------------------------------

@pytest.mark.parametrize("path", [
    "/orders?", "/orders?date_range_only=true&", "/orders/search?", "/orders/by-isbn/I1?",
])
def test_end_date_excludes_the_next_day(staff, path):
    result = staff.get(path + "start_date=2023-01-31&end_date=2023-01-31")
    assert {order["SaleDate"] for order in result.get_json()["orders"]} == {"2023-01-31"}


def test_end_date_in_reports_excludes_the_next_day(staff):
    window = "start_date=2023-01-31&end_date=2023-01-31"
    assert [m["month"] for m in staff.get(f"/orders/summary?{window}").get_json()["summary"]] == ["2023-01"]
    assert staff.get(f"/orders/books-sold/B1?{window}").get_json()["total_books_sold"] == 3


@pytest.mark.parametrize("path", ["/orders", "/orders/search", "/orders/by-isbn/I1"])
@pytest.mark.parametrize("query", [
    "page=0", "page=-1", "page=99999999999999999999", "page=abc", "start_date=2023-13-01", "end_date=x",
    "start_date=2023-02-01&end_date=2023-01-01",
])
def test_bad_paging_or_dates_are_422(staff, path, query):
    assert staff.get(f"{path}?{query}").status_code == 422


@pytest.mark.parametrize("path", ["/orders?order_id=", "/orders/search?search="])
def test_order_id_search_matches_the_whole_term(staff, path):
    assert ids(staff.get(path + "107020-2")) == ["107020-2"]
    assert ids(staff.get(path + "107020")) == ["107020-1", "107020-2"]
    assert ids(staff.get(path + "%25")) == []
    assert ids(staff.get(path + "%22)(")) == []


def test_like_wildcards_are_literal(staff):
    assert ids(staff.get("/orders/search?book_title=%25")) == ["107020-1", "107021-1"]
    assert [b["BookID"] for b in staff.get("/books?title=%25").get_json()["books"]] == ["B1"]


def test_isbn_and_book_filters_can_be_combined(staff):
    assert ids(staff.get("/orders?isbn=I1&book_id=B1")) == ["107020-1", "107021-1"]


def test_by_isbn_counts_each_order_once(staff):
    result = staff.get("/orders/by-isbn/I1")
    assert result.get_json()["count"] == 2
    assert ids(result) == ["107020-1", "107021-1"]


def test_summary_counts_orders_not_lines(staff):
    assert staff.get("/orders/summary").get_json()["summary"] == [
        {"month": "2023-01", "order_count": 2, "total_items": 4},
        {"month": "2023-02", "order_count": 1, "total_items": 4},
    ]


# --- catalogue --------------------------------------------------------------

def test_genre_and_series_filters_can_be_combined(staff):
    books = staff.get("/books?genre=mystery&series_id=S1").get_json()["books"]
    assert [b["BookID"] for b in books] == ["B1"]


@pytest.mark.parametrize("path", [
    "/books/bestsellers?limit=-1", "/books/bestsellers?days=99999999", "/books/B1?days=99999999",
    "/authors/prolific?limit=-1",
])
def test_out_of_range_numbers_are_422(staff, path):
    assert staff.get(path).status_code == 422


def test_edition_without_price_does_not_break_sales_report(admin):
    admin.post("/books", {"BookID": "B3", "Title": "Free", "editions": [{"ISBN": "I3"}]})
    assert admin.get("/orders/books-sold/B3").status_code == 200


@pytest.mark.parametrize("path,body", [
    ("/authors", {"AuthID": "A3", "FirstName": "C", "LastName": "D", "Birthday": "nope"}),
    ("/authors", {"AuthID": "A3", "FirstName": "C", "LastName": "D", "HrsWritingPerDay": -1}),
    ("/authors", {"AuthID": "A" * 11, "FirstName": "C", "LastName": "D"}),
    ("/authors", {"AuthID": "A3", "FirstName": None, "LastName": "D"}),
    ("/publishers", {"PubID": "P2", "PublishingHouse": {"a": 1}}),
    ("/publishers", {"PubID": "P2", "PublishingHouse": "X", "YearEstablished": "old"}),
    ("/books", {"BookID": "B3", "Title": "T", "editions": [{"ISBN": "I3", "Price": -4}]}),
    ("/books", {"BookID": "B3", "Title": "T", "editions": [{"Price": 4}]}),
    ("/books", {"BookID": "B3", "Title": "T", "info": "x"}),
    ("/books", {"BookID": "B3", "Title": None}),
])
def test_invalid_catalogue_data_is_rejected(admin, path, body):
    assert admin.post(path, body).status_code in (400, 422)


@pytest.mark.parametrize("path", ["/authors", "/publishers", "/books", "/orders"])
def test_non_object_body_is_400(admin, path):
    assert admin.post(path, [1]).status_code == 400


def test_unknown_author_reference_is_409(admin):
    assert admin.post("/books", {"BookID": "B3", "Title": "T", "AuthID": "nope"}).status_code == 409


def test_deleting_a_book_never_orphans_its_records(admin):
    assert admin.delete("/books/B1").status_code == 400
    assert admin.delete("/books/B2").status_code == 400
    assert admin.get("/editions/I1").get_json()["book"]["BookID"] == "B1"


def test_book_with_only_info_can_be_deleted(admin):
    admin.post("/books", {"BookID": "B3", "Title": "T", "info": {"Genre": "g"}})
    assert admin.delete("/books/B3").status_code == 200
    assert admin.get("/books/B3").status_code == 404
