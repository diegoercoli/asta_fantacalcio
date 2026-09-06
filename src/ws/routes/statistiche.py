# ws/routes/statistiche.py
from flask import Blueprint, jsonify, request
from src.model.Calciatore import Calciatore
from src.model.Quotazione import Quotazione
from src.model.Statistica import Statistica
from src.ws.schemas.ConfrontoSchema import ConfrontoCalciatoreSchema
from src.ws.schemas.StatisticaSchema import StatisticaSchema
from src.ws.services.statistiche_service import (
    MAX_CALCIATORI_CONFRONTO,
    StatisticheService,
)


def _parse_ids_confronto(ids_param):
    """Validate the `ids` query param of the confronto endpoint.

    Returns (ids, None) on success or (None, error_message) on failure. Ids are
    deduplicated preserving the requested order.
    """
    if ids_param is None or ids_param.strip() == "":
        return None, (
            "Parametro 'ids' obbligatorio: indica da 1 a "
            f"{MAX_CALCIATORI_CONFRONTO} id di calciatori separati da virgola, "
            "es. ids=2764,5841."
        )

    ids = []
    for token in ids_param.split(","):
        token = token.strip()
        if token == "":
            continue
        try:
            id_calciatore = int(token)
        except ValueError:
            return None, (
                f"Parametro 'ids' non valido: '{token}' non e' un id numerico. "
                "Usa solo numeri interi separati da virgola, es. ids=2764,5841."
            )
        if id_calciatore not in ids:
            ids.append(id_calciatore)

    if not ids:
        return None, (
            "Parametro 'ids' obbligatorio: indica da 1 a "
            f"{MAX_CALCIATORI_CONFRONTO} id di calciatori separati da virgola, "
            "es. ids=2764,5841."
        )

    if len(ids) > MAX_CALCIATORI_CONFRONTO:
        return None, (
            f"Puoi confrontare al massimo {MAX_CALCIATORI_CONFRONTO} calciatori: "
            f"hai indicato {len(ids)} id distinti. "
            f"Riduci la lista a {MAX_CALCIATORI_CONFRONTO} id, es. ids=2764,5841."
        )

    return ids, None


def create_statistiche_blueprint(db):
    statistiche_bp = Blueprint("statistiche", __name__)
    service = StatisticheService(db, Calciatore, Quotazione, Statistica)
    schema = StatisticaSchema(many=True)
    confronto_schema = ConfrontoCalciatoreSchema(many=True)

    @statistiche_bp.route("/statistiche/confronto", methods=["GET"])
    def get_confronto_statistiche():
        """
        Compare 1 to 5 players season by season (analytics page + hover popover).

        Query param: `ids` (mandatory, comma separated integers, 1..5 after dedup).
        Ids without a matching calciatore are reported in `non_trovati`, not as an error.
        """
        ids, error = _parse_ids_confronto(request.args.get("ids"))
        if error is not None:
            return jsonify({"success": False, "error": error}), 400

        try:
            confronto = service.get_confronto(ids)
            data = confronto_schema.dump(confronto["data"])
            return (
                jsonify(
                    {
                        "success": True,
                        "count": len(data),
                        "stagioni": confronto["stagioni"],
                        "metriche": service.get_metriche_confronto(),
                        "non_trovati": confronto["non_trovati"],
                        "data": data,
                    }
                ),
                200,
            )

        except Exception as e:
            return (
                jsonify({"success": False, "error": f"Database error: {str(e)}"}),
                500,
            )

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
