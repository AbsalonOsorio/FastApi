import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = os.path.dirname(os.path.realpath(__file__))
DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'movies.sqlite')}"

engine = create_engine(DATABASE_URL, echo=True)  # echo=True muestra el SQL en consola
Session = sessionmaker(bind=engine)
Base = declarative_base()