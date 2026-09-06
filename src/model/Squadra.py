from sqlalchemy import Column, Integer, Float, ForeignKey, String
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.ext.declarative import declarative_base

from src.model.Base import Base
from src.model.Quotazione import Quotazione


class Squadra(Base):
    __tablename__ = 'squadra'

    Id = Column(Integer, primary_key=True)
    Nome = Column(String, nullable=False)

    #calciatori = relationship(lambda: Quotazione, back_populates="squadra")

    calciatori = relationship("Quotazione", back_populates="squadra")
