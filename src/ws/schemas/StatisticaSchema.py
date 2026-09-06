# src/ws/schemas/statistica_schema.py
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema, fields
from src.model.Statistica import Statistica
from src.ws.schemas.CalciatoreSchema import CalciatoreSchema


class StatisticaSchema(SQLAlchemyAutoSchema):
    #calciatore = fields.Nested(CalciatoreSchema)
    class Meta:
        model = Statistica
        include_relationships = True
        load_instance = True
