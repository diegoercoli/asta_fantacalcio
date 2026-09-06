# src/ws/schemas/stagione_schema.py
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema
from src.model.Stagione import Stagione

class StagioneSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Stagione
        include_relationships = True
        load_instance = True
