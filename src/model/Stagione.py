from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from src.model.Base import Base


class Stagione(Base):
    __tablename__ = 'stagione'
    IdStagione = Column(String, primary_key=True)
    statistiche = relationship("Statistica", back_populates="stagione")  # added