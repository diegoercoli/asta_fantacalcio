# ws/services/calciatori_service.py
from sqlalchemy import desc


class CalciatoriService:
    """Service class for calciatori-related operations.

    Dedicated service (instead of QuotazioniService) because the search returns a
    calciatore-centric row joining Calciatore + Quotazione + Squadra, while
    QuotazioniService is built around the single Quotazione model it receives.
    """

    def __init__(self, db, Calciatore, Quotazione, Squadra):
        self.db = db
        self.Calciatore = Calciatore
        self.Quotazione = Quotazione
        self.Squadra = Squadra

    def search_calciatori(self, search=None, limit=20):
        """Search players inside the current auction pool (i.e. with a quotazione).

        `search` is an optional case-insensitive substring of Calciatore.Nome.
        Results are ordered by CostoAttuale descending and capped to `limit`.
        """
        query = (
            self.db.session.query(
                self.Calciatore.Id.label("Id"),
                self.Calciatore.Nome.label("Nome"),
                self.Quotazione.Ruolo.label("Ruolo"),
                self.Squadra.Nome.label("Squadra"),
                self.Quotazione.CostoAttuale.label("CostoAttuale"),
            )
            .join(self.Quotazione, self.Quotazione.IdCalciatore == self.Calciatore.Id)
            .outerjoin(self.Squadra, self.Squadra.Id == self.Quotazione.IdSquadra)
        )

        if search:
            query = query.filter(self.Calciatore.Nome.ilike(f"%{search}%"))

        return (
            query.order_by(desc(self.Quotazione.CostoAttuale))
            .limit(limit)
            .all()
        )
