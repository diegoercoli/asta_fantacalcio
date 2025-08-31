from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()
from sqlalchemy import Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import relationship


class Statistica(Base):
    __tablename__ = 'statistica'
    Id = Column(Integer, primary_key=True, autoincrement=True)  # surrogate key
    IdCalciatore = Column(Integer, ForeignKey('calciatore.Id'), nullable=False)
    IdStagione = Column(String, ForeignKey('stagione.IdStagione'), nullable=False)
    R = Column(Float)
    Rm = Column(Float)
    Nome = Column(String)
    Squadra = Column(String)
    Pv = Column(Float)
    Mv = Column(Float)
    Fm = Column(Float)
    Gf = Column(Integer)
    Gs = Column(Integer)
    Rp = Column(Integer)
    Rc = Column(Integer)
    R_plus = Column("R+", Integer)
    R_minus = Column("R-", Integer)
    Ass = Column(Integer)
    Amm = Column(Integer)
    Esp = Column(Integer)
    Au = Column(Integer)

    calciatore = relationship("Calciatore", back_populates="statistiche")
    stagione = relationship("Stagione", back_populates="statistiche")