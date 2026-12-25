"""The permission table from the README, executed against every registered route."""
import pytest

PUBLIC, STAFF, ADMIN = "public", "staff", "admin"

PERMISSIONS = {
    ("GET", "/api/v1/test"): PUBLIC,
    ("POST", "/api/v1/auth/login"): PUBLIC,
    ("POST", "/api/v1/auth/logout"): PUBLIC,
    ("GET", "/api/v1/auth/me"): STAFF,
    ("GET", "/api/v1/auth/users"): ADMIN,
    ("GET", "/api/v1/orders"): STAFF,
    ("GET", "/api/v1/orders/search"): STAFF,
    ("GET", "/api/v1/orders/summary"): STAFF,
    ("GET", "/api/v1/orders/<order_id>"): STAFF,
    ("GET", "/api/v1/orders/by-isbn/<isbn>"): STAFF,
    ("GET", "/api/v1/orders/books-sold/<book_id>"): STAFF,
    ("POST", "/api/v1/orders"): ADMIN,
    ("PUT", "/api/v1/orders/<order_id>"): ADMIN,
    ("DELETE", "/api/v1/orders/<order_id>"): ADMIN,
    ("GET", "/api/v1/books"): STAFF,
    ("GET", "/api/v1/books/search"): STAFF,
    ("GET", "/api/v1/books/bestsellers"): STAFF,
    ("GET", "/api/v1/books/series/<series_id>"): STAFF,
    ("GET", "/api/v1/books/<book_id>"): STAFF,
    ("POST", "/api/v1/books"): ADMIN,
    ("PUT", "/api/v1/books/<book_id>"): ADMIN,
    ("DELETE", "/api/v1/books/<book_id>"): ADMIN,
    ("GET", "/api/v1/editions"): STAFF,
    ("GET", "/api/v1/editions/<isbn>"): STAFF,
    ("GET", "/api/v1/authors"): STAFF,
    ("GET", "/api/v1/authors/search"): STAFF,
    ("GET", "/api/v1/authors/prolific"): STAFF,
    ("GET", "/api/v1/authors/<auth_id>"): STAFF,
    ("POST", "/api/v1/authors"): ADMIN,
    ("PUT", "/api/v1/authors/<auth_id>"): ADMIN,
    ("DELETE", "/api/v1/authors/<auth_id>"): ADMIN,
    ("GET", "/api/v1/publishers"): STAFF,
    ("GET", "/api/v1/publishers/<pub_id>"): STAFF,
    ("POST", "/api/v1/publishers"): ADMIN,
    ("PUT", "/api/v1/publishers/<pub_id>"): ADMIN,
    ("DELETE", "/api/v1/publishers/<pub_id>"): ADMIN,
}


def test_every_route_is_in_the_table(app):
    registered = {
        (method, rule.rule)
        for rule in app.url_map.iter_rules()
        for method in rule.methods - {"HEAD", "OPTIONS"}
    }
    assert registered == set(PERMISSIONS)


@pytest.mark.parametrize("route,level", PERMISSIONS.items(), ids=lambda v: " ".join(v) if isinstance(v, tuple) else v)
def test_access(anon, staff, route, level):
    method, rule = route
    path = rule.removeprefix("/api/v1")
    for name in ("order_id", "isbn", "book_id", "series_id", "auth_id", "pub_id"):
        path = path.replace(f"<{name}>", "missing")
    json = {} if method in ("POST", "PUT") else None

    anon_blocked = anon.request(method, path, json).status_code == 401
    staff_status = staff.request(method, path, json).status_code

    assert anon_blocked == (level != PUBLIC) or path == "/auth/login"
    assert (staff_status == 403) == (level == ADMIN)
    assert staff_status < 500


def test_admin_can_manage_orders(admin):
    order = {"OrderID": "N-1", "SaleDate": "2023-03-01", "items": [{"ISBN": "I1", "Quantity": 2}]}
    assert admin.post("/orders", order).status_code == 201
    assert admin.put("/orders/N-1", {"items": [{"ISBN": "I2", "Quantity": 3}]}).status_code == 200
    items = admin.get("/orders/N-1").get_json()["order"]["OrderDetails"]
    assert [(i["ISBN"], i["Quantity"]) for i in items] == [("I2", 3)]
    assert admin.delete("/orders/N-1").status_code == 200
    assert admin.get("/orders/N-1").status_code == 404
