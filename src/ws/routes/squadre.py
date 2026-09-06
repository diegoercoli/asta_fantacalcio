from flask import Blueprint, jsonify
from src.model.Squadra import Squadra
from src.model.Quotazione import Quotazione
from src.ws.schemas.SquadraSchema import SquadraSchema
from src.ws.services.squadre_service import SquadreService

def create_squadre_blueprint(db):
    squadre_bp = Blueprint('squadre', __name__)
    service = SquadreService(db, Squadra, Quotazione)
    schema = SquadraSchema(many=True)



    @squadre_bp.route('/squadre', methods=['GET'])
    def get_squadre():
        try:
            squadre = service.get_squadre_with_quotazioni()
            return jsonify({
                'success': True,
                'data': schema.dump(squadre),
                'count': len(squadre)
            }), 200
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    return squadre_bp
