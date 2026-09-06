# src/ws/schemas/ConfrontoSchema.py
from marshmallow import Schema, fields


class StatisticaStagioneSchema(Schema):
    """One season of a player's serie, with every metric exposed.

    The frontend switches the compared criterion client-side, so all metrics
    travel together. `R+`/`R-` must keep those exact JSON keys even though the
    model maps them as R_plus/R_minus.
    """

    stagione = fields.String(attribute="IdStagione")
    Pv = fields.Float(allow_none=True)
    Mv = fields.Float(allow_none=True)
    Fm = fields.Float(allow_none=True)
    Gf = fields.Integer(allow_none=True)
    Gs = fields.Integer(allow_none=True)
    Rp = fields.Integer(allow_none=True)
    Rc = fields.Integer(allow_none=True)
    R_plus = fields.Integer(attribute="R_plus", data_key="R+", allow_none=True)
    R_minus = fields.Integer(attribute="R_minus", data_key="R-", allow_none=True)
    Ass = fields.Integer(allow_none=True)
    Amm = fields.Integer(allow_none=True)
    Esp = fields.Integer(allow_none=True)
    Au = fields.Integer(allow_none=True)


class ConfrontoCalciatoreSchema(Schema):
    """A player of the comparison, with his per-season serie."""

    Id = fields.Integer()
    Nome = fields.String()
    Ruolo = fields.String(allow_none=True)
    Squadra = fields.String(allow_none=True)
    serie = fields.List(fields.Nested(StatisticaStagioneSchema))
