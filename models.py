"""SQLAlchemy database models."""

import datetime as dt

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


class User(Base):
    """An account that can log in and manage events."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    hashed_password: Mapped[str] = mapped_column(String(100))


class Event(Base):
    """A company event."""

    __tablename__ = "events"
    __table_args__ = (CheckConstraint("max_capacity > 0", name="ck_capacity_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    date: Mapped[dt.date]
    location: Mapped[str] = mapped_column(String(200))
    max_capacity: Mapped[int]


class Registration(Base):
    """One employee's registration for one event."""

    __tablename__ = "registrations"
    # The database itself blocks duplicate registrations.
    __table_args__ = (
        UniqueConstraint("event_id", "employee_email", name="uq_event_employee"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Deleting an event also deletes its registrations.
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"))
    employee_name: Mapped[str] = mapped_column(String(100))
    employee_email: Mapped[str] = mapped_column(String(254))
    registered_at: Mapped[dt.datetime] = mapped_column(server_default=func.now())
