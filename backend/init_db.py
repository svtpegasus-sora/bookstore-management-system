"""Create the database and every table in schema.sql. Safe to run again: existing data is kept."""
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from config import Config


def init_db():
    url = make_url(Config.SQLALCHEMY_DATABASE_URI)
    with create_engine(url.set(database=None)).begin() as connection:
        connection.exec_driver_sql(f"CREATE DATABASE IF NOT EXISTS `{url.database}`")

    lines = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8").splitlines()
    sql = "\n".join(line for line in lines if not line.startswith("--"))
    with create_engine(url).begin() as connection:
        for statement in filter(str.strip, sql.split(";")):
            connection.exec_driver_sql(statement)


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
