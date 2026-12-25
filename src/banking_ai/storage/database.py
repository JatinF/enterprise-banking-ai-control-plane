# language: Python 3.12, file: src/banking_ai/storage/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from banking_ai.configuration.settings import get_settings


class Base(DeclarativeBase):
    pass


def get_engine():
    settings = get_settings()
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    return create_engine(settings.database_url, connect_args=connect_args, future=True)


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
