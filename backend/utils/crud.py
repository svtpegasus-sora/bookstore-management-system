"""Create, update and delete, shared by authors and publishers."""
from flask import abort, jsonify

from models import db
from utils.validation import clean_fields, json_body


def create_row(model, fields, required):
    key = fields[0]
    values = clean_fields(model, json_body(), fields, required=required)
    if db.session.get(model, values[key]):
        abort(400, f"{model.__name__} with this ID already exists")
    row = model(**values)
    db.session.add(row)
    db.session.commit()
    return jsonify({"message": f"{model.__name__} created successfully", model.__tablename__: row.to_dict()}), 201


def update_row(model, key, fields):
    row = db.get_or_404(model, key, description=f"{model.__name__} not found")
    for name, value in clean_fields(model, json_body(), fields[1:]).items():
        setattr(row, name, value)
    db.session.commit()
    return jsonify({"message": f"{model.__name__} updated successfully", model.__tablename__: row.to_dict()})


def delete_row(model, key, children):
    """Refuse while children (the name of a relationship) exist: SQLAlchemy would orphan them."""
    row = db.get_or_404(model, key, description=f"{model.__name__} not found")
    if getattr(row, children):
        abort(400, f"Cannot delete {model.__tablename__} with associated {children}")
    db.session.delete(row)
    db.session.commit()
    return jsonify({"message": f"{model.__name__} deleted successfully"})
