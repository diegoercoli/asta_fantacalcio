# src/ws/schemas/calciatore_schema.py
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema
from src.model.Calciatore import Calciatore

class CalciatoreSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Calciatore
        include_relationships = True
        load_instance = True
        fields = ("Id", "Nome")  # Include only Id and Nome