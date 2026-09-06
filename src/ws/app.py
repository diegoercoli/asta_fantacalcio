# ws/app.py
from flask import Flask
import sys
import os
from src.model.Calciatore import Calciatore
from src.model.Squadra import Squadra
from src.model.Quotazione import Quotazione
from src.model.Stagione import Stagione
from src.model.Statistica import Statistica
from src.ws.config import config
from src.ws.middleware.error_handlers import register_error_handlers
from src.ws.extensions import db  # <-- import db here

# Add parent directory to path to import models
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))


def create_app(config_name='default'):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # Initialize extensions
    db.init_app(app)

    # Register blueprints (import inside to avoid circular import)
    from src.ws.routes import register_blueprints
    register_blueprints(app, db)

    # Register error handlers
    register_error_handlers(app)

    # Create tables
    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    # Entry point for running the API directly (python src/ws/app.py or the
    # IDE Run button). Needs the repo root on PYTHONPATH for the `src....`
    # imports above to resolve.
    app = create_app(os.getenv('FLASK_ENV', 'development'))
    app.run(
        host=os.getenv('HOST', '0.0.0.0'),
        port=int(os.getenv('PORT', 5000)),
        debug=app.config['DEBUG']
    )
