import json

from flask import Flask, jsonify, request
from flask_jwt_extended import JWTManager, verify_jwt_in_request
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config
from models import User, db
from routes import register_routes
from utils.auth import limiter

# Every other endpoint needs a login, so a new route is private unless it is listed here.
PUBLIC_ENDPOINTS = {"test_route", "auth.login", "auth.logout"}


def create_app(config_class=Config):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_class)
    if app.config["TRUSTED_PROXY_COUNT"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=app.config["TRUSTED_PROXY_COUNT"])

    db.init_app(app)
    limiter.init_app(app)
    register_jwt(app)
    register_error_handlers(app)
    register_routes(app)

    @app.route("/api/v1/test", methods=["GET"])
    def test_route():
        return jsonify({"message": "API is working!"}), 200

    @app.before_request
    def require_login():
        if request.endpoint and request.endpoint not in PUBLIC_ENDPOINTS:
            verify_jwt_in_request()

    return app


def register_jwt(app):
    jwt = JWTManager(app)

    # Loading the user on every request means a deleted or demoted account loses access at once.
    @jwt.user_lookup_loader
    def load_user(_header, payload):
        return db.session.get(User, int(payload["sub"]))

    @jwt.invalid_token_loader
    def invalid_token(_reason):
        return jsonify({"message": "Invalid session, please log in again"}), 401


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        response = error.get_response()  # keeps headers such as Allow
        response.data = json.dumps({"message": error.description})
        response.content_type = "application/json"
        return response

    @app.errorhandler(IntegrityError)
    def handle_conflict(error):
        db.session.rollback()
        app.logger.warning("Integrity error: %s", error.orig)
        return jsonify({"message": "The ID already exists, or a referenced record does not"}), 409

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        db.session.rollback()
        app.logger.exception("Unhandled error")
        return jsonify({"message": "Internal server error"}), 500


if __name__ == "__main__":
    # Development server: localhost only. Run "flask run --debug" for auto-reload.
    create_app().run(port=5000)
