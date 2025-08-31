from sqlalchemy import Column, Integer, Float, ForeignKey, String
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class Quotazione(Base):
    __tablename__ = 'quotazione'

    Id = Column(Integer, primary_key=True, autoincrement=True)
    IdCalciatore = Column(Integer, ForeignKey('calciatore.Id'), nullable=False)
    IdSquadra = Column(Integer, ForeignKey('squadra.Id'), nullable=False)  # added FK
    Ruolo = Column(String(5), nullable=True)
    CostoIniziale = Column(Float, nullable=True)
    CostoAttuale = Column(Float, nullable=True)

    calciatore = relationship("Calciatore")
    squadra = relationship("Squadra", back_populates="calciatori")