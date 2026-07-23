"""
database.py
Creates the SQLAlchemy engine and session pointed at your Supabase Postgres
database. Every other file that needs the database imports from here.
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Copy .env.example to .env and fill in your "
        "Supabase connection string (Project Settings -> Database -> Connection string -> URI)."
    )

# pool_pre_ping avoids "connection has been closed" errors if Supabase's
# free-tier database goes idle and needs to wake back up.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency — yields a database session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()