from sqlalchemy import Column, Integer, Float, ForeignKey, String
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

from src.model.Base import Base
from src.model.StatisticheSummary import StatisticheSummary


class Quotazione(Base):
    __tablename__ = 'quotazione'

    Id = Column(Integer, primary_key=True, autoincrement=True)
    IdCalciatore = Column(Integer, ForeignKey('calciatore.Id'), nullable=False)
    IdSquadra = Column(Integer, ForeignKey('squadra.Id'), nullable=False)  # added FK
    Ruolo = Column(String(5), nullable=True)
    CostoIniziale = Column(Float, nullable=True)
    CostoAttuale = Column(Float, nullable=True)

    calciatore = relationship("Calciatore", back_populates="quotazioni")
    squadra = relationship("Squadra", back_populates="calciatori")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._statistiche_summary = None

    @property
    def statistiche_summary(self):
        """
        Get the StatisticheSummary object.
        This property can be set from business logic and is JSON serializable.
        """
        return self._statistiche_summary

    @statistiche_summary.setter
    def statistiche_summary(self, value):
        """
        Set the StatisticheSummary object.
        Accepts either a StatisticheSummary instance or a dictionary.
        """
        if isinstance(value, StatisticheSummary):
            self._statistiche_summary = value
        elif isinstance(value, dict):
            # Convert dictionary to StatisticheSummary object
            self._statistiche_summary = StatisticheSummary(**value)
        elif value is None:
            self._statistiche_summary = None
        else:
            raise ValueError("statistiche_summary must be a StatisticheSummary instance, dict, or None")

