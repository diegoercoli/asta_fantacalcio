from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from src.model.Base import Base


class Calciatore(Base):
    __tablename__ = 'calciatore'
    Id = Column(Integer, primary_key=True)
    Nome = Column(String, nullable=False)
    AnnoNascita = Column(Integer, nullable=True)

    statistiche = relationship("Statistica", back_populates="calciatore")
    quotazioni = relationship("Quotazione", back_populates="calciatore")
