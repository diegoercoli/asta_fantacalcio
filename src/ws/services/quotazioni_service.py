# ws/services/quotazioni_service.py
from sqlalchemy import asc, desc
from sqlalchemy.orm import joinedload


class QuotazioniService:
    """Service class for quotazioni-related operations"""

    def __init__(self, db, model):
        self.db = db
        self.Quotazione = model

    def get_quotazioni_by_role(self, role):
        """Get all quotazioni for a specific role with nested calciatore and squadra"""
        quotazioni = (
            self.db.session.query(self.Quotazione)
            .options(
                joinedload(self.Quotazione.calciatore),  # eagerly load calciatore
                joinedload(self.Quotazione.squadra)  # eagerly load squadra
            )
            .filter(self.Quotazione.Ruolo.ilike(f"%{role}%"))
            .order_by(desc(self.Quotazione.CostoAttuale))
            .all()
        )
        return quotazioni  # return the full objects, Marshmallow will handle serialization

    def get_available_roles(self):
        """Get all available roles in the database"""
        roles = self.db.session.query(self.Quotazione.Ruolo) \
            .filter(self.Quotazione.Ruolo.isnot(None)) \
            .distinct() \
            .all()

        return [role[0] for role in roles if role[0]]
