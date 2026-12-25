"""Checks for everything that comes from a request. Each helper aborts with a 4xx on bad input."""
import json
from datetime import date, datetime, timedelta

from flask import abort, request
from sqlalchemy import Date, Integer, Numeric, String

from models import Order

MAX_INT = 2 ** 31 - 1


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Request body must be a JSON object")
    try:
        json.dumps(data, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:
        abort(400, "Request body contains invalid Unicode")
    return data


def parse_date(value, name):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        abort(422, f"Invalid {name}. Expected YYYY-MM-DD")


def int_arg(name, default, minimum, maximum):
    raw = request.args.get(name)
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        abort(422, f"{name} must be a whole number")
    if not minimum <= value <= maximum:
        abort(422, f"{name} must be between {minimum} and {maximum}")
    return value


def clean_fields(model, data, fields, required=()):
    """Return the given fields found in data, checked against the type and size of the model's columns."""
    if not isinstance(data, dict):
        abort(422, f"{model.__name__} must be a JSON object")
    missing = [name for name in required if data.get(name) in (None, "")]
    if missing:
        abort(400, f"Required: {', '.join(missing)}")

    cleaned = {}
    for name in fields:
        if name not in data:
            continue
        value, column = data[name], model.__table__.c[name]
        if value is None:
            if not column.nullable:
                abort(422, f"{name} must not be null")
        elif isinstance(column.type, String):  # Text is a String too
            if not isinstance(value, str) or (column.type.length and len(value) > column.type.length):
                abort(422, f"{name} must be text of at most {column.type.length or 'any'} characters")
        elif isinstance(column.type, Integer):
            if type(value) is not int or not 0 <= value <= MAX_INT:
                abort(422, f"{name} must be a whole number of 0 or more")
        elif isinstance(column.type, Numeric):
            limit = 10 ** (column.type.precision - column.type.scale)
            if type(value) not in (int, float) or not 0 <= value < limit or round(value, column.type.scale) >= limit:
                abort(422, f"{name} must be a number from 0 to below {limit}")
        elif isinstance(column.type, Date):
            value = parse_date(value, name)
        cleaned[name] = value
    return cleaned


def filter_by_sale_date(query):
    """Apply the start_date and end_date query parameters. Both days are included."""
    start, end = (
        parse_date(request.args[name], name) if request.args.get(name, "").strip() else None
        for name in ("start_date", "end_date")
    )
    if start and end and start > end:
        abort(422, "start_date must not be after end_date")
    if start:
        query = query.filter(Order.SaleDate >= start)
    if end:
        query = query.filter(Order.SaleDate <= end)
    return query


def last_days():
    """The period (start, end) described by the days query parameter."""
    days = int_arg("days", 30, 0, 36500)
    return days, date.today() - timedelta(days=days), date.today()
