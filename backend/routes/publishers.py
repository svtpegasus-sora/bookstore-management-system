from flask import Blueprint, jsonify, request

from models import Publisher, db
from utils.auth import admin_required
from utils.crud import create_row, delete_row, update_row

publishers_bp = Blueprint('publishers', __name__)

PUBLISHER_FIELDS = ("PubID", "PublishingHouse", "City", "State", "Country", "YearEstablished", "MarketingSpend")


@publishers_bp.route('/publishers', methods=['GET'])
def get_all_publishers():
    query = Publisher.query
    if name := request.args.get('name'):
        query = query.filter(Publisher.PublishingHouse.contains(name, autoescape=True))
    if country := request.args.get('country'):
        query = query.filter(Publisher.Country.contains(country, autoescape=True))
    publishers = query.all()
    return jsonify({"count": len(publishers), "publishers": [publisher.to_dict() for publisher in publishers]})


@publishers_bp.route('/publishers/<pub_id>', methods=['GET'])
def get_publisher(pub_id):
    publisher = db.get_or_404(Publisher, pub_id, description="Publisher not found")
    return jsonify({"publisher": publisher.to_dict()})


@publishers_bp.route('/publishers', methods=['POST'])
@admin_required
def create_publisher():
    return create_row(Publisher, PUBLISHER_FIELDS, required=("PubID", "PublishingHouse"))


@publishers_bp.route('/publishers/<pub_id>', methods=['PUT'])
@admin_required
def update_publisher(pub_id):
    return update_row(Publisher, pub_id, PUBLISHER_FIELDS)


@publishers_bp.route('/publishers/<pub_id>', methods=['DELETE'])
@admin_required
def delete_publisher(pub_id):
    return delete_row(Publisher, pub_id, children="editions")
