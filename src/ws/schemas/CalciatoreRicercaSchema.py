# src/ws/schemas/CalciatoreRicercaSchema.py
from marshmallow import Schema, fields


class CalciatoreRicercaSchema(Schema):
    """Flat shape used by the /calciatori search endpoint.

    Ruolo/Squadra/CostoAttuale come from the current quotazione.
    """

    Id = fields.Integer()
    Nome = fields.String()
    Ruolo = fields.String(allow_none=True)
    Squadra = fields.String(allow_none=True)
    CostoAttuale = fields.Float(allow_none=True)
