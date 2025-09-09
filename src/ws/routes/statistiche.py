# ws/routes/statistiche.py
from flask import Blueprint, jsonify, request
from src.model.Calciatore import Calciatore
from src.model.Quotazione import Quotazione
from src.model.Statistica import Statistica
from src.ws.schemas.StatisticaSchema import StatisticaSchema
from src.ws.services.statistiche_service import StatisticheService


def create_statistiche_blueprint(db):
    statistiche_bp = Blueprint("statistiche", __name__)
    service = StatisticheService(db, Calciatore, Quotazione, Statistica)
    schema = StatisticaSchema(many=True)

    @statistiche_bp.route("/statistiche/<id_calciatore>", methods=["GET"])
    def get_statistiche_by_idcalciatore(id_calciatore):
        """"
        Return statistics related to a player
        """
        try:
            statistiche = service.get_statistiche_by_id(id_calciatore)
            return (
                jsonify(
                    {
                        "success": True,
                        "data": schema.dump(statistiche),
                        "count": len(statistiche),
                    }
                ),
                200,
            )

        except Exception as e:
            return (
                jsonify({"success": False, "error": f"Database error: {str(e)}"}),
                500,
            )

        return statistiche_bp

    @statistiche_bp.route("/<role>/statistiche", methods=["GET"])
    def get_statistiche_by_role_and_name(role):
        """
        Return statistics related to a player given his name and current role in quotazioni
        """
        try:
            nome = request.args.get("name")
            if not nome:
                statistiche = service.get_statistiche_by_role(role)
            else:
                statistiche = service.get_statistiche_by_role_and_name(role, nome)
            return (
                jsonify(
                    {
                        "success": True,
                        "data": schema.dump(statistiche),
                        "count": len(statistiche),
                        "filters": {"name": nome, "role": role},
                    }
                ),
                200,
            )

        except Exception as e:
            return (
                jsonify({"success": False, "error": f"Database error: {str(e)}"}),
                500,
            )

    return statistiche_bp
