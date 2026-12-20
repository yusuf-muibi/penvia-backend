import logging

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from .config import Config
from .extensions import db, jwt, mail, migrate


def create_app(config=None):
    """Application factory. Pass a dict to override the environment based config (used in tests)."""
    app = Flask(__name__)
    app.config.update(config if config is not None else Config.load())

    db.init_app(app)
    jwt.init_app(app)
    mail.init_app(app)
    migrate.init_app(app, db)

    from .auth import auth_bp
    from .budget import budget_bp
    from .cli import register_cli

    app.register_blueprint(auth_bp)
    app.register_blueprint(budget_bp, url_prefix="/api/v1")
    register_cli(app)
    register_error_handlers(app)

    if not app.debug and not app.testing:
        logging.basicConfig(level=logging.INFO)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    return app


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unhandled exception")
        return jsonify({"error": "An unexpected error occurred. Please try again later."}), 500

    @jwt.unauthorized_loader
    def missing_token(reason):
        return jsonify({"error": "Authentication required."}), 401

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return jsonify({"error": "Invalid token."}), 401

    @jwt.expired_token_loader
    def expired_token(header, payload):
        return jsonify({"error": "Token has expired. Please log in again."}), 401
