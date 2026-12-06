"""SQLAlchemy database engine, declarative base, and session management."""
from collections.abc import Generator
from typing import Tuple

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config.settings import get_settings


class Base(DeclarativeBase):
    """Shared declarative base for all DriveEase SQLAlchemy ORM models."""


settings = get_settings()

if settings.database_url.startswith("sqlite"):
    engine = create_engine(
        settings.database_url,
        echo=settings.DB_ECHO,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(
        settings.database_url,
        echo=settings.DB_ECHO,
        pool_pre_ping=True,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_recycle=1800,
    )

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection(db: Session | None = None) -> Tuple[bool, str]:
    """Verify MySQL connectivity using a lightweight SELECT 1 probe."""
    owns_session = db is None
    session = db or SessionLocal()
    try:
        session.execute(text("SELECT 1"))
        return True, "Database connection successful."
    except Exception as exc:
        return False, f"Database connection failed: {exc.__class__.__name__}"
    finally:
        if owns_session:
            session.close()


def init_db_tables() -> None:
    """Create all registered ORM tables if they do not exist."""
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
