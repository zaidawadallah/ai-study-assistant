"""AI Study Assistant — Flask application factory."""

from __future__ import annotations

import logging

from flask import Flask

from .config import Config
from .service import StudyService
from .storage import StudySetRepository


def create_app(overrides: dict | None = None) -> Flask:
    """Create and configure the Flask app.

    ``overrides`` lets tests swap settings (e.g. an in-memory database) and
    inject a custom ``STUDY_SERVICE``.
    """
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    app.extensions["repository"] = StudySetRepository(app.config["DATABASE_PATH"])
    app.extensions["study_service"] = app.config.get("STUDY_SERVICE") or StudyService.from_config(app.config)

    from .routes import bp, register_error_handlers

    app.register_blueprint(bp)
    register_error_handlers(app)
    return app
