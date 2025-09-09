# ws/routes/__init__.py
from src.ws.routes.health import health_bp
from src.ws.routes.quotazioni import create_quotazioni_blueprint
from src.ws.routes.squadre import create_squadre_blueprint
from src.ws.routes.statistiche import create_statistiche_blueprint


def register_blueprints(app, db):
    """Register all blueprints with the Flask app"""

    # Blueprints created via factory functions (pass db explicitly)
    app.register_blueprint(create_squadre_blueprint(db), url_prefix='/api')
    app.register_blueprint(create_statistiche_blueprint(db), url_prefix='/api')
    app.register_blueprint(create_quotazioni_blueprint(db), url_prefix='/api')

    # Health check doesn’t need db, so it stays simple
    app.register_blueprint(health_bp, url_prefix='/api')
