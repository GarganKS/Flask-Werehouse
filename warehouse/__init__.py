from flask import Flask

from .config import Config
from .extensions import db, migrate


def create_app(config_class=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.from_prefixed_env()
    if config_class is not None:
        app.config.from_object(config_class)
    app.json.ensure_ascii = False

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401
    from .views import bp

    app.register_blueprint(bp)
    return app
