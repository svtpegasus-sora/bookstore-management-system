from flask import Blueprint, abort, jsonify
from flask_jwt_extended import create_access_token, current_user, set_access_cookies, unset_jwt_cookies

from models import User
from utils.auth import admin_required, is_failed_login, limiter, login_key
from utils.validation import json_body

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/auth/login', methods=['POST'])
@limiter.limit("5 per 15 minutes", key_func=login_key, deduct_when=is_failed_login,
               error_message="Too many failed logins. Try again in 15 minutes.")
@limiter.limit("50 per 15 minutes", deduct_when=is_failed_login,
               error_message="Too many failed logins. Try again in 15 minutes.")
def login():
    """Check the credentials and store the token in an HttpOnly cookie, out of reach of scripts."""
    data = json_body()
    username, password = data.get('username'), data.get('password')
    if not isinstance(username, str) or not isinstance(password, str):
        abort(400, "Username and password are required")

    user = User.query.filter_by(username=username).first()
    if not User.password_matches(user, password):
        return jsonify({"message": "Invalid credentials"}), 401

    response = jsonify({"message": "Login successful", "user": user.to_dict()})
    set_access_cookies(response, create_access_token(identity=str(user.id)))
    return response


@auth_bp.route('/auth/logout', methods=['POST'])
def logout():
    response = jsonify({"message": "Logged out"})
    unset_jwt_cookies(response)
    return response


@auth_bp.route('/auth/me', methods=['GET'])
def me():
    return jsonify({"user": current_user.to_dict()}), 200


@auth_bp.route('/auth/users', methods=['GET'])
@admin_required
def get_all_users():
    return jsonify({"users": [user.to_dict() for user in User.query.all()]}), 200
