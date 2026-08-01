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
