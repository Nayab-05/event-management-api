"""Password hashing and JWT authentication."""

import datetime as dt
import os

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

import services
from db import get_db
from models import User

SECRET_KEY = os.getenv("JWT_SECRET", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters. Check .env.")

ALGORITHM = "HS256"
TOKEN_MINUTES = 30

# Tells Swagger where to log in, which enables the "Authorize" button.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def hash_password(password: str) -> str:
    """Turn a password into a salted bcrypt hash."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Check a password against its stored hash."""
    encoded = password.encode()
    return len(encoded) <= 72 and bcrypt.checkpw(encoded, hashed.encode())


def create_token(username: str) -> str:
    """Create a signed token that expires after TOKEN_MINUTES."""
    expires = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=TOKEN_MINUTES)
    return jwt.encode({"sub": username, "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(
    token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)
) -> User:
    """Return the logged-in user, or raise 401."""
    error = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]}
        )
    except jwt.InvalidTokenError as exc:
        raise error from exc
    user = await services.get_user(db, payload["sub"])
    if user is None:
        raise error
    return user
