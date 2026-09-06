# ws/services/squadre_service.py
import sys
import os

from src.model.Quotazione import Quotazione
from src.model.Squadra import Squadra
# ws/services/squadre_service.py
class SquadreService:
    def __init__(self, db, Squadra, Quotazione):
        self.db = db
        self.Squadra = Squadra
        self.Quotazione = Quotazione

    def get_squadre_with_quotazioni(self):
        squadre_with_quotazioni = self.db.session.query(self.Squadra) \
            .join(self.Quotazione, self.Squadra.Id == self.Quotazione.IdSquadra) \
            .distinct() \
            .all()
        return [squadra for squadra in squadre_with_quotazioni]
