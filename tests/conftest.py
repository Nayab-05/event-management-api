"""Test setup: every test runs against a clean, separate test database."""

import os

import pytest
from dotenv import load_dotenv

load_dotenv()
test_url = os.getenv("TEST_DATABASE_URL", "")
# Tests delete all tables, so refuse anything that is not clearly a test database.
if not test_url.endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL must point to a database ending in _test")
os.environ["DATABASE_URL"] = test_url

from fastapi.testclient import TestClient  # noqa: E402

from db import Base, engine  # noqa: E402
from main import app  # noqa: E402


async def drop_tables():
    """Remove all tables."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)


async def create_tables():
    """Create all tables."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)


@pytest.fixture
def client():
    """A test client with empty tables."""
    with TestClient(app) as test_client:
        test_client.portal.call(drop_tables)
        test_client.portal.call(create_tables)
        yield test_client


@pytest.fixture
def headers(client):
    """Authorization header of a logged-in user."""
    user = {"username": "tester", "password": "secret123"}
    client.post("/auth/register", json=user)
    token = client.post("/auth/login", data=user).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def event():
    """Valid event data with a capacity of two."""
    return {"title": "Python Workshop", "description": "Hands-on training",
            "date": "2026-11-20", "location": "Room 1", "max_capacity": 2}
