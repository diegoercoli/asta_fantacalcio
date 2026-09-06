# ws/routes/calciatori.py
from flask import Blueprint, jsonify, request

from src.model.Calciatore import Calciatore
from src.model.Quotazione import Quotazione
from src.model.Squadra import Squadra
from src.ws.schemas.CalciatoreRicercaSchema import CalciatoreRicercaSchema
from src.ws.services.calciatori_service import CalciatoriService

DEFAULT_LIMIT = 20
MAX_LIMIT = 50


def create_calciatori_blueprint(db):
    calciatori_bp = Blueprint('calciatori', __name__)
    service = CalciatoriService(db, Calciatore, Quotazione, Squadra)
    schema = CalciatoreRicercaSchema(many=True)

    @calciatori_bp.route('/calciatori', methods=['GET'])
    def search_calciatori():
        """
        Search players of the current auction pool by name substring.

        Query params: `search` (optional, case-insensitive), `limit`
        (optional, default 20, max 50).
        """
        search = (request.args.get('search') or '').strip()
        limit_param = request.args.get('limit')

        if limit_param is None or limit_param.strip() == '':
            limit = DEFAULT_LIMIT
        else:
            try:
                limit = int(limit_param.strip())
            except ValueError:
                return jsonify({
                    'success': False,
                    'error': (
                        f"Parametro 'limit' non valido: '{limit_param}' non e' un numero intero. "
                        f"Usa un intero compreso tra 1 e {MAX_LIMIT} (default {DEFAULT_LIMIT})."
                    )
                }), 400

            if limit < 1 or limit > MAX_LIMIT:
                return jsonify({
                    'success': False,
                    'error': (
                        f"Parametro 'limit' fuori intervallo: {limit}. "
                        f"Usa un intero compreso tra 1 e {MAX_LIMIT} (default {DEFAULT_LIMIT})."
                    )
                }), 400

        try:
            calciatori = service.search_calciatori(search=search, limit=limit)
            return jsonify({
                'success': True,
                'data': schema.dump(calciatori),
                'count': len(calciatori)
            }), 200

        except Exception as e:
            return jsonify({
                'success': False,
                'error': f'Database error: {str(e)}'
            }), 500

    return calciatori_bp
