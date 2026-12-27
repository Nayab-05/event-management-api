"""Database connection and configuration (async SQLAlchemy 2.0)."""

import os
from collections.abc import AsyncIterator

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

# Read settings from the .env file (real environment variables take priority).
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env.")

engine = create_async_engine(DATABASE_URL)
# expire_on_commit=False keeps objects readable after commit.
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class for all database models."""


async def get_db() -> AsyncIterator[AsyncSession]:
    """Provide one database session per request and close it afterwards."""
    async with SessionLocal() as session:
        yield session
