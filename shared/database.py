"""
Database connection and session management for the MSO Data RAG system.
Provides SQLAlchemy engine and session factory.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from contextlib import contextmanager
from typing import Generator

from shared.config import settings
from shared.models import Base


# Create database engine
def get_engine():
    """Create and return a SQLAlchemy engine."""
    return create_engine(
        settings.database_url,
        echo=settings.environment == "development",
        poolclass=NullPool,
        connect_args={"connect_timeout": 10} if "postgresql" in settings.database_url else {},
    )


# Create session factory
engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables (create if not exist)."""
    Base.metadata.create_all(bind=engine)
    print("Database initialized successfully")


def get_db() -> Generator[Session, None, None]:
    """Dependency injection for database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Context manager for database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
