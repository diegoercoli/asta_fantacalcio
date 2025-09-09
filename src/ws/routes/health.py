# ws/routes/health.py
from flask import Blueprint, jsonify

health_bp = Blueprint('health', __name__)


@health_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'message': 'Football API is running'
    }), 200


@health_bp.route('/roles', methods=['GET'])
def get_available_roles():
    """Get all available roles in the database"""
    from ..services.quotazioni_service import QuotazioniService

    try:
        roles = QuotazioniService.get_available_roles()
        return jsonify({
            'success': True,
            'data': roles,
            'count': len(roles)
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Database error: {str(e)}'
        }), 500
