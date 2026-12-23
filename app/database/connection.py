import logging
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import OperationalError
from app.config import settings

logger = logging.getLogger(__name__)

_active_dialect: str = "unknown"
_primary_engine = None
_readonly_engine = None


def create_db_engine(url: str, is_readonly: bool = False):
    """
    Creates an optimized SQLAlchemy engine with connection pooling and timeouts.
    """
    connect_args = {}
    if "sqlite" in url:
        connect_args["check_same_thread"] = False
        connect_args["timeout"] = settings.QUERY_TIMEOUT_SECONDS
        return create_engine(url, connect_args=connect_args, echo=False)
    else:
        # PostgreSQL connection arguments
        connect_args["connect_timeout"] = 5
        if is_readonly:
            connect_args["options"] = f"-c default_transaction_read_only=on -c statement_timeout={settings.QUERY_TIMEOUT_SECONDS * 1000}"
        return create_engine(
            url,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
            pool_recycle=300,
            connect_args=connect_args,
            echo=False,
        )


def get_engine(readonly: bool = False):
    """
    Returns primary or read-only engine. Automatically falls back to SQLite
    if PostgreSQL is unreachable and USE_SQLITE_FALLBACK is enabled.
    """
    global _primary_engine, _readonly_engine, _active_dialect

    target_url = settings.READONLY_DATABASE_URL if (readonly and settings.READONLY_DATABASE_URL) else settings.DATABASE_URL
    
    # Try PostgreSQL first
    try:
        temp_engine = create_db_engine(target_url, is_readonly=readonly)
        with temp_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        _active_dialect = "postgresql"
        if readonly:
            _readonly_engine = temp_engine
            return _readonly_engine
        else:
            _primary_engine = temp_engine
            return _primary_engine
    except Exception as e:
        logger.warning(f"Could not connect to PostgreSQL ({e}).")
        if settings.USE_SQLITE_FALLBACK:
            sqlite_url = f"sqlite:///{settings.SQLITE_PATH}"
            logger.info(f"Failing back to SQLite at: {sqlite_url}")
            _active_dialect = "sqlite"
            fallback_engine = create_db_engine(sqlite_url, is_readonly=False)
            return fallback_engine
        raise


def get_active_dialect() -> str:
    global _active_dialect
    if _active_dialect == "unknown":
        try:
            get_engine(readonly=True)
        except Exception:
            _active_dialect = "sqlite" if settings.USE_SQLITE_FALLBACK else "postgresql"
    return _active_dialect


def get_session(readonly: bool = False) -> Generator[Session, None, None]:
    """
    Dependency / Generator for database sessions.
    """
    engine = get_engine(readonly=readonly)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_connection() -> dict:
    """
    Tests database connectivity and returns metadata.
    """
    try:
        engine = get_engine(readonly=True)
        with engine.connect() as conn:
            res = conn.execute(text("SELECT 1")).scalar()
            return {
                "status": "connected",
                "dialect": engine.dialect.name,
                "url": str(engine.url).split("@")[-1] if "@" in str(engine.url) else str(engine.url),
                "test_query_result": res,
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
        }
