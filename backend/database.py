"""SQLAlchemy engine, session factory and declarative base for StudyTrack."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Keep the SQLite file next to this module so the app works no matter
# which directory uvicorn is launched from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLALCHEMY_DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'studytrack.db')}"

# check_same_thread=False is required for SQLite when FastAPI serves
# requests from multiple threads sharing the same connection pool.
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def run_lightweight_migrations() -> None:
    """Add columns that were introduced after a database already existed.

    Base.metadata.create_all() only creates tables that are missing - it
    never alters an existing table's columns. This app has no formal
    migration framework (SQLite + a small project doesn't need Alembic), so
    new columns are added here with a plain ALTER TABLE, guarded by a check
    against PRAGMA table_info so it's a no-op once the column exists.
    """
    with engine.connect() as connection:
        existing_columns = {
            row[1] for row in connection.exec_driver_sql("PRAGMA table_info(notes)")
        }
        if "embedding" not in existing_columns:
            connection.exec_driver_sql("ALTER TABLE notes ADD COLUMN embedding TEXT")
            connection.commit()
