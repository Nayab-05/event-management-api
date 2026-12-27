"""Pydantic schemas for request validation and responses."""

import datetime as dt
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

# Text that is trimmed first, so "   " counts as empty.
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class EventCreate(BaseModel):
    """Data needed to create or fully update an event."""

    title: ShortText
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    date: dt.date
    location: ShortText
    max_capacity: int = Field(gt=0, le=100_000)


class EventResponse(EventCreate):
    """An event as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int


class RegistrationCreate(BaseModel):
    """Data needed to register an employee."""

    employee_name: Name
    employee_email: EmailStr


class RegistrationResponse(BaseModel):
    """A registration as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    employee_name: str
    employee_email: str
    registered_at: dt.datetime


class UserCreate(BaseModel):
    """Data needed to create an account."""

    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=50)]
    # bcrypt accepts at most 72 bytes.
    password: str = Field(min_length=8, max_length=72, pattern=r"^[\x20-\x7E]+$")


class UserResponse(BaseModel):
    """Public account details (never includes the password)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class Token(BaseModel):
    """JWT access token."""

    access_token: str
    token_type: str = "bearer"
