import os

from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()


def require_env(name, min_length=1):
    """Read a mandatory setting. The app must not start with a missing or weak one."""
    value = os.getenv(name, "")
    if len(value) < min_length:
        raise RuntimeError(f"{name} must be set to at least {min_length} character(s). See backend/.env.example.")
    return value


class Config:
    SQLALCHEMY_DATABASE_URI = URL.create(
        "mysql+pymysql",
        username=require_env("DB_USERNAME"),
        password=require_env("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "bookstore"),
    )
    # hide_parameters keeps customer data and password hashes out of error logs.
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 10, "max_overflow": 5, "pool_timeout": 30, "pool_pre_ping": True, "hide_parameters": True,
    }

    # 43 characters is what secrets.token_urlsafe(32) gives. It also rules out the old default key.
    JWT_SECRET_KEY = require_env("JWT_SECRET_KEY", min_length=43)
    JWT_ACCESS_TOKEN_EXPIRES = 3600  # 1 hour
    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_COOKIE_SECURE = os.getenv("JWT_COOKIE_SECURE", "true").lower() != "false"
    JWT_COOKIE_SAMESITE = "Strict"
    JWT_ERROR_MESSAGE_KEY = "message"

    MAX_CONTENT_LENGTH = 1024 * 1024
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    TRUSTED_PROXY_COUNT = int(os.getenv("TRUSTED_PROXY_COUNT", "0"))

    API_PREFIX = "/api/v1"
