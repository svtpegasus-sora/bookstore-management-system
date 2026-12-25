import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import PASSWORD, Client
from models import User, db

BACKEND = Path(__file__).parent.parent


@pytest.mark.parametrize("body", [
    None, [], "text", {}, {"username": "admin"}, {"username": "admin", "password": 1},
    {"username": {"a": 1}, "password": "x"}, {"username": "admin", "password": None},
    {"username": "admin", "password": "\ud800"},
])
def test_malformed_login_is_400(anon, body):
    assert anon.post("/auth/login", body).status_code == 400


def test_password_longer_than_bcrypt_limit_is_401(anon):
    assert anon.post("/auth/login", {"username": "admin", "password": "x" * 100}).status_code == 401


def test_failed_logins_are_limited(app):
    client = Client(app)
    wrong = {"username": "admin", "password": "wrong"}
    assert [client.post("/auth/login", wrong).status_code for _ in range(6)] == [401] * 5 + [429]
    # The right password is refused too while locked, and changing case does not get around it.
    assert client.post("/auth/login", {"username": "ADMIN", "password": PASSWORD}).status_code == 429
    # Another account on the same network still works.
    assert client.post("/auth/login", {"username": "staff", "password": PASSWORD}).status_code == 200


def test_successful_logins_do_not_count(app):
    for _ in range(8):
        Client(app, "admin")


def test_token_is_only_in_an_httponly_cookie(anon):
    response = anon.post("/auth/login", {"username": "admin", "password": PASSWORD})
    assert "access_token" not in response.get_json()
    cookies = {c.split("=")[0]: c for c in response.headers.getlist("Set-Cookie")}
    assert "HttpOnly" in cookies["access_token_cookie"]
    assert "SameSite=Strict" in cookies["access_token_cookie"]


def test_write_without_csrf_token_is_refused(admin):
    admin.headers = {}
    assert admin.delete("/orders/107020-1").status_code == 401
    assert admin.get("/orders/107020-1").status_code == 200


def test_logout_clears_the_session(admin):
    assert admin.post("/auth/logout").status_code == 200
    assert admin.get("/auth/me").status_code == 401


def test_deleted_user_loses_access(app, staff):
    with app.app_context():
        User.query.filter_by(username="staff").delete()
        db.session.commit()
    assert staff.get("/orders").status_code == 401


def test_other_origins_get_no_cors_headers(anon):
    for origin in ("http://evil.test", "http://localhost:3000"):
        response = anon.http.get("/api/v1/test", headers={"Origin": origin})
        assert "Access-Control-Allow-Origin" not in response.headers


@pytest.mark.parametrize("name,value", [
    ("JWT_SECRET_KEY", ""), ("JWT_SECRET_KEY", "too-short"), ("DB_PASSWORD", ""), ("DB_USERNAME", ""),
])
def test_app_refuses_to_start_without_secrets(name, value):
    result = subprocess.run([sys.executable, "-c", "import app"], cwd=BACKEND, capture_output=True, text=True,
                            env={**os.environ, name: value})
    assert result.returncode != 0
    assert name in result.stderr
    assert not value or value not in result.stderr


@pytest.mark.parametrize("password", ["", "admin123"])
def test_seed_users_refuses_weak_passwords(password):
    env = {**os.environ, "ADMIN_PASSWORD": password, "STAFF_PASSWORD": password}
    result = subprocess.run([sys.executable, "seed_users.py"], cwd=BACKEND, capture_output=True, text=True, env=env)
    assert result.returncode != 0


def test_seed_users_resets_existing_passwords(app):
    env = {**os.environ, "ADMIN_PASSWORD": "a-brand-new-password", "STAFF_PASSWORD": "another-new-password"}
    subprocess.run([sys.executable, "seed_users.py"], cwd=BACKEND, check=True, capture_output=True, env=env)
    client = Client(app)
    assert client.post("/auth/login", {"username": "admin", "password": PASSWORD}).status_code == 401
    assert client.post("/auth/login", {"username": "admin", "password": "a-brand-new-password"}).status_code == 200


def test_dev_server_is_local_and_not_in_debug_mode(monkeypatch):
    import runpy

    import flask
    calls = []
    monkeypatch.setattr(flask.Flask, "run", lambda self, *args, **kwargs: calls.append(kwargs))
    runpy.run_path(str(BACKEND / "app.py"), run_name="__main__")
    assert len(calls) == 1
    assert calls[0].get("host") in (None, "127.0.0.1", "localhost")
    assert not calls[0].get("debug")
