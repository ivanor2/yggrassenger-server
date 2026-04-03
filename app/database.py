from sqlmodel import SQLModel, create_engine, Session
from contextlib import contextmanager
from .config import settings


engine = create_engine(
    settings.db_url,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False
)

@contextmanager
def get_db_context():
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()

def get_db():
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()

def init_db():
    """Создание всех таблиц напрямую через SQLModel"""
    SQLModel.metadata.create_all(engine)
    print("✅ Database tables created")