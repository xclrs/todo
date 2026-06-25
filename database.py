from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from config import settings


engine = create_engine(settings.database_url)

SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)

def get_db():
    with SessionLocal() as db:
        yield db

class Base(DeclarativeBase):
    pass

