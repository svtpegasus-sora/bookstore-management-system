from .auth import auth_bp
from .authors import authors_bp
from .books import books_bp
from .orders import orders_bp
from .publishers import publishers_bp


def register_routes(app):
    for blueprint in (auth_bp, books_bp, authors_bp, orders_bp, publishers_bp):
        app.register_blueprint(blueprint, url_prefix=app.config["API_PREFIX"])
