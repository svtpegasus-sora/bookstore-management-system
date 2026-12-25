"""Tests run against a real MySQL server. The database is rebuilt, so its name must end in _test."""
import os
import secrets

os.environ["DB_NAME"] = os.getenv("TEST_DB_NAME", "bookstore_test")
os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["JWT_COOKIE_SECURE"] = "false"
assert os.environ["DB_NAME"].endswith("_test"), "refusing to wipe a database not named *_test"

from datetime import date

import bcrypt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from app import create_app
from config import Config
from init_db import init_db
from models import (
    Author, Award, Book, Checkout, Edition, Info, Order, OrderDetail, Publisher, Rating, Series, User, db,
)
from utils.auth import limiter

PASSWORD = "correct-horse-battery"
PASSWORD_HASH = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(4))  # few rounds, to keep the tests fast
API = "/api/v1"


@pytest.fixture(scope="session")
def app():
    app = create_app()
    app.config["PROPAGATE_EXCEPTIONS"] = False
    return app


def pytest_sessionstart(session):
    url = make_url(Config.SQLALCHEMY_DATABASE_URI)
    with create_engine(url.set(database="")).begin() as connection:
        connection.exec_driver_sql(f"DROP DATABASE IF EXISTS `{url.database}`")
    init_db()


@pytest.fixture(autouse=True)
def data(app):
    """Reset every table to a small known data set before each test."""
    with app.app_context():
        limiter.reset()
        for table in reversed(db.metadata.sorted_tables):
            db.session.execute(table.delete())
        db.session.execute(User.__table__.insert(), [
            {"username": name, "email": f"{name}@example.com", "role": role, "password_hash": PASSWORD_HASH}
            for name, role in (("admin", "admin"), ("staff", "user"))
        ])
        db.session.add_all([
            Author(AuthID="A1", FirstName="Ann", LastName="Smith"),
            Author(AuthID="A2", FirstName="Bob", LastName="Jones"),
            Publisher(PubID="P1", PublishingHouse="House"),
            Series(SeriesID="S1", SeriesName="Saga"),
        ])
        db.session.flush()
        db.session.add_all([
            Book(BookID="B1", Title="100% Cotton", AuthID="A1"),
            Book(BookID="B2", Title="Plain Tales", AuthID="A2"),
        ])
        db.session.flush()
        db.session.add_all([
            Info(BookID="B1", Genre="Mystery", SeriesID="S1", VolumeNumber=1, StaffComment="internal"),
            Edition(ISBN="I1", BookID="B1", PubID="P1", Formatt="Hardcover", Price=10),
            Edition(ISBN="I2", BookID="B2", PubID="P1", Formatt="Paperback", Price=5),
            Award(BookID="B2", AwardName="Prize", YearWon=2020),
            Rating(ReviewID=1, BookID="B2", Rating=5, ReviewerID=1),
            Checkout(BookID="B2", CheckoutMonth=1, NumberOfCheckouts=3),
        ])
        db.session.add_all([
            Order(OrderID="107020-1", SaleDate=date(2023, 1, 31)),
            Order(OrderID="107020-2", SaleDate=date(2023, 1, 31)),
            Order(OrderID="107021-1", SaleDate=date(2023, 2, 1)),
        ])
        db.session.flush()
        db.session.add_all([
            OrderDetail(OrderID="107020-1", ItemID="1", ISBN="I1", Quantity=2),
            OrderDetail(OrderID="107020-1", ItemID="2", ISBN="I1", Quantity=1),
            OrderDetail(OrderID="107020-2", ItemID="1", ISBN="I2", Quantity=1),
            OrderDetail(OrderID="107021-1", ItemID="1", ISBN="I1", Quantity=4),
        ])
        db.session.commit()
        db.session.remove()


class Client:
    """Test client that prefixes the API path and sends the CSRF token, like the browser app does."""

    def __init__(self, app, username=None):
        self.http = app.test_client()
        self.headers = {}
        if username:
            response = self.post("/auth/login", {"username": username, "password": PASSWORD})
            assert response.status_code == 200
            self.headers = {"X-CSRF-TOKEN": self.http.get_cookie("csrf_access_token").value}

    def request(self, method, path, json=None):
        return self.http.open(API + path, method=method, json=json, headers=self.headers)

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, json=None):
        return self.request("POST", path, json)

    def put(self, path, json=None):
        return self.request("PUT", path, json)

    def delete(self, path):
        return self.request("DELETE", path)


@pytest.fixture
def anon(app):
    return Client(app)


@pytest.fixture
def staff(app):
    return Client(app, "staff")


@pytest.fixture
def admin(app):
    return Client(app, "admin")
