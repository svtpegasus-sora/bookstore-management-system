from functools import wraps

from flask import abort, request
from flask_jwt_extended import current_user
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)


def admin_required(fn):
    """Allow admins only. The login itself is checked for every request in app.py."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_user.role != "admin":
            abort(403, "Admin privileges required")
        return fn(*args, **kwargs)

    return wrapper


def login_key():
    """Address plus username, so that one user's typos do not lock out a whole shop."""
    data = request.get_json(silent=True)
    username = data.get("username") if isinstance(data, dict) else None
    return f"{get_remote_address()}|{str(username).casefold()}"


def is_failed_login(response):
    return response.status_code == 401
