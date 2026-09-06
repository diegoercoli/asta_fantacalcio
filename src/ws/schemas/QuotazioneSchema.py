# src/ws/schemas/quotazione_schema.py
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema, fields
from src.model.Quotazione import Quotazione
from src.ws.schemas.CalciatoreSchema import CalciatoreSchema
from src.ws.schemas.SquadraSchema import SquadraSchema

from marshmallow import fields
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema


class QuotazioneSchema(SQLAlchemyAutoSchema):
    calciatore = fields.Nested(CalciatoreSchema)
    squadra = fields.Nested(SquadraSchema)

    # Add statistiche_summary field
    statistiche_summary = fields.Method("get_statistiche_summary")

    def get_statistiche_summary(self, obj):
        """Serialize statistiche_summary to dictionary/JSON"""
        if obj.statistiche_summary is not None:
            return obj.statistiche_summary.to_dict()
        return None

    class Meta:
        model = Quotazione
        include_relationships = True
        load_instance = True
        fields = ("Id", "Ruolo", "CostoIniziale", "CostoAttuale", "calciatore", "squadra", "statistiche_summary")