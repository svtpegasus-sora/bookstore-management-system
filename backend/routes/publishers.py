from flask import Blueprint, request, jsonify
from models import db, Publisher
from utils.auth import admin_required
from utils.validation import clean_fields, json_body

publishers_bp = Blueprint('publishers', __name__)

PUBLISHER_FIELDS = ("PubID", "PublishingHouse", "City", "State", "Country", "YearEstablished", "MarketingSpend")

@publishers_bp.route('/publishers', methods=['GET'])
def get_all_publishers():
    """
    Get all publishers with optional filtering
    """
    # Query parameters
    name = request.args.get('name')
    country = request.args.get('country')

    # Base query
    query = Publisher.query

    # Apply filters
    if name:
        query = query.filter(Publisher.PublishingHouse.icontains(name, autoescape=True))
    if country:
        query = query.filter(Publisher.Country.icontains(country, autoescape=True))

    # Execute query
    publishers = query.all()

    return jsonify({
        "count": len(publishers),
        "publishers": [publisher.to_dict() for publisher in publishers]
    }), 200

@publishers_bp.route('/publishers/<pub_id>', methods=['GET'])
def get_publisher(pub_id):
    """
    Get a specific publisher by ID
    """
    publisher = db.session.get(Publisher, pub_id)

    if not publisher:
        return jsonify({"message": "Publisher not found"}), 404

    return jsonify({"publisher": publisher.to_dict()}), 200

@publishers_bp.route('/publishers', methods=['POST'])
@admin_required
def create_publisher():
    """
    Create a new publisher (admin only)
    """
    fields = clean_fields(Publisher, json_body(), PUBLISHER_FIELDS, required=("PubID", "PublishingHouse"))
    publisher = Publisher(**fields)
    db.session.add(publisher)
    db.session.commit()

    return jsonify({
        "message": "Publisher created successfully",
        "publisher": publisher.to_dict()
    }), 201

@publishers_bp.route('/publishers/<pub_id>', methods=['PUT'])
@admin_required
def update_publisher(pub_id):
    """
    Update a publisher (admin only)
    """
    publisher = db.session.get(Publisher, pub_id)

    if not publisher:
        return jsonify({"message": "Publisher not found"}), 404

    for name, value in clean_fields(Publisher, json_body(), PUBLISHER_FIELDS[1:]).items():
        setattr(publisher, name, value)
    db.session.commit()

    return jsonify({
        "message": "Publisher updated successfully",
        "publisher": publisher.to_dict()
    }), 200

@publishers_bp.route('/publishers/<pub_id>', methods=['DELETE'])
@admin_required
def delete_publisher(pub_id):
    """
    Delete a publisher (admin only)
    """
    publisher = db.session.get(Publisher, pub_id)

    if not publisher:
        return jsonify({"message": "Publisher not found"}), 404

    # Check if publisher has any editions
    if publisher.editions:
        return jsonify({"message": "Cannot delete publisher with associated editions"}), 400

    db.session.delete(publisher)
    db.session.commit()

    return jsonify({"message": "Publisher deleted successfully"}), 200
