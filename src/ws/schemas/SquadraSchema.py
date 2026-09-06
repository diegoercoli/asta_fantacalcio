# src/ws/schemas/squadra_schema.py
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema
from src.model.Squadra import Squadra

class SquadraSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Squadra
        include_relationships = True
        load_instance = True
        fields = ("Id", "Nome")  # Include only Id and Nome
