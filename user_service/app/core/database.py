from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base
from typing import Generator
from app.config.settings import settings

connect_args = (
    {"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)
engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# Create Base class that will be used for model definitions
# Use type annotation that works with mypy
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
