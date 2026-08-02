"""Application factory and API-wide configuration."""

import os

from flask import Flask, jsonify
from flask_jwt_extended import JWTManager

from .extensions import bcrypt, db, migrate


def create_app(test_config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL", f"sqlite:///{os.path.join(app.instance_path, 'workouts.db')}"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JWT_SECRET_KEY=os.environ.get("JWT_SECRET_KEY", "dev-jwt-only-change-me"),
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    jwt = JWTManager(app)

    # Keep all authentication failures JSON-based and avoid uncaught JWT errors.
    @jwt.unauthorized_loader
    def missing_token(reason):
        return jsonify({"errors": [reason]}), 401

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return jsonify({"errors": [reason]}), 401

    @jwt.expired_token_loader
    def expired_token(_jwt_header, _jwt_payload):
        return jsonify({"errors": ["Token has expired."]}), 401

    # Import models before Flask-Migrate reads SQLAlchemy metadata.
    from . import models  # noqa: F401
    from .resources import api_bp

    app.register_blueprint(api_bp)

    @app.get("/")
    def index():
        """Provide a friendly response when the API base URL is opened."""
        return (
            jsonify(
                {
                    "message": "Workout Tracker API is running",
                    "available_endpoints": [
                        "/signup",
                        "/register",
                        "/login",
                        "/me",
                        "/workouts",
                    ],
                }
            ),
            200,
        )

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"errors": ["Resource not found."]}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"errors": ["Method not allowed."]}), 405

    return app
