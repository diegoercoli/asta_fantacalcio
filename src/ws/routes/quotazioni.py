from flask import Blueprint, jsonify

from src.model.Calciatore import Calciatore
from src.model.Quotazione import Quotazione
from src.model.Statistica import Statistica
from src.ws.schemas.QuotazioneSchema import QuotazioneSchema
from src.ws.services.quotazioni_service import QuotazioniService
from src.ws.services.statistiche_service import StatisticheService


def create_quotazioni_blueprint(db):
    quotazioni_bp = Blueprint('quotazioni', __name__)
    service = QuotazioniService(db, Quotazione)
    service_statistics = StatisticheService(db, Calciatore, Quotazione, Statistica)
    schema = QuotazioneSchema(many=True)

    @quotazioni_bp.route('/<role>/quotazioni_stats', methods=['GET'])
    def get_quotazioni_stats_by_role(role):
        """
            Return quotazioni given a certain role
            """
        try:
            quotazioni = service.get_quotazioni_by_role(role)
            for quotazione in quotazioni:
                quotazione.statistiche_summary = service_statistics.get_summary_statistics(quotazione.IdCalciatore)

            return jsonify({
                'success': True,
                'data': schema.dump(quotazioni),
                'count': len(quotazioni),
                'filters': {
                    'role': role
                }
            }), 200

        except Exception as e:
            return jsonify({
                'success': False,
                'error': f'Database error: {str(e)}'
            }), 500

    return quotazioni_bp


    @quotazioni_bp.route('/<role>/quotazioni', methods=['GET'])
    def get_quotazioni_by_role(role):
        """
        Return quotazioni given a certain role
        """
        try:
            quotazioni = service.get_quotazioni_by_role(role)
            return jsonify({
                'success': True,
                'data': schema.dump(quotazioni),
                'count': len(quotazioni),
                'filters': {
                    'role': role
                }
            }), 200

        except Exception as e:
            return jsonify({
                'success': False,
                'error': f'Database error: {str(e)}'
            }), 500

    return quotazioni_bp

