from sqlalchemy import Column, Float, Integer, String

from bd.database import Base


class Movie(Base):
    __tablename__ = 'movies'

    id = Column(Integer, primary_key=True)
    titulo = Column(String)
    descripcion = Column(String)
    año = Column(Integer)
    rating = Column(Float)
    categoria = Column(String)