from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings


BASE_DIR = Path(__file__).resolve().parents[2]

if settings.DATABASE_URL.strip():
    database_url = make_url(settings.DATABASE_URL.strip())

    # Use psycopg 3 for PostgreSQL connections.
    if database_url.drivername in ("postgres", "postgresql"):
        database_url = database_url.set(
            drivername="postgresql+psycopg"
        )

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
    )

else:
    # Keep the existing local SQLite database.
    DATABASE_PATH = BASE_DIR / "twiggy_genie.db"

    database_url = URL.create(
        drivername="sqlite",
        database=str(DATABASE_PATH),
    )

    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


DATABASE_URL = database_url

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()