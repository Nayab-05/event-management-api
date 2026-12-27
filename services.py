"""Business logic and database operations."""

import datetime as dt

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models import Event, Registration, User
from schemas import EventCreate, RegistrationCreate


class NotFoundError(Exception):
    """The requested record does not exist."""


class ConflictError(Exception):
    """The request breaks a business rule."""


async def create_event(db: AsyncSession, data: EventCreate) -> Event:
    """Save a new event."""
    event = Event(**data.model_dump())
    db.add(event)
    await db.commit()
    return event


async def list_events(
    db: AsyncSession, skip: int, limit: int, title: str | None, date: dt.date | None
) -> list[Event]:
    """Return events, optionally filtered by title and date, one page at a time."""
    query = select(Event).order_by(Event.id)
    if title:
        # Case-insensitive partial match; autoescape treats % and _ as normal text.
        query = query.where(Event.title.icontains(title, autoescape=True))
    if date:
        query = query.where(Event.date == date)
    return list(await db.scalars(query.offset(skip).limit(limit)))


async def get_event(db: AsyncSession, event_id: int, lock: bool = False) -> Event:
    """Return one event. With lock=True the row stays locked until commit."""
    event = await db.get(Event, event_id, with_for_update=lock)
    if event is None:
        raise NotFoundError("Event not found")
    return event


async def _count_registrations(db: AsyncSession, event_id: int) -> int:
    """Count the registrations of one event."""
    query = select(func.count()).where(Registration.event_id == event_id)
    return await db.scalar(query)


async def update_event(db: AsyncSession, event_id: int, data: EventCreate) -> Event:
    """Replace all fields of an event."""
    event = await get_event(db, event_id, lock=True)
    if data.max_capacity < await _count_registrations(db, event_id):
        raise ConflictError("Capacity cannot be lower than current registrations")
    for field, value in data.model_dump().items():
        setattr(event, field, value)
    await db.commit()
    return event


async def delete_event(db: AsyncSession, event_id: int) -> None:
    """Delete an event."""
    await db.delete(await get_event(db, event_id))
    await db.commit()


async def register(db: AsyncSession, event_id: int, data: RegistrationCreate) -> Registration:
    """Register an employee, enforcing capacity and no duplicates."""
    # The row lock makes simultaneous requests for this event wait in a queue,
    # so two people can never take the last seat together.
    event = await get_event(db, event_id, lock=True)
    email = data.employee_email.lower()

    duplicate = await db.scalar(
        select(Registration.id).where(
            Registration.event_id == event_id, Registration.employee_email == email
        )
    )
    if duplicate:
        raise ConflictError("Employee is already registered for this event")
    if await _count_registrations(db, event_id) >= event.max_capacity:
        raise ConflictError("Event capacity has been reached")

    registration = Registration(
        event_id=event_id, employee_name=data.employee_name, employee_email=email
    )
    db.add(registration)
    await db.commit()
    await db.refresh(registration)  # load the database-generated timestamp
    return registration


async def list_registrations(
    db: AsyncSession, event_id: int, skip: int, limit: int
) -> list[Registration]:
    """Return the registrations of one event."""
    await get_event(db, event_id)
    query = select(Registration).where(Registration.event_id == event_id)
    return list(await db.scalars(query.order_by(Registration.id).offset(skip).limit(limit)))


async def cancel_registration(db: AsyncSession, registration_id: int) -> None:
    """Cancel (delete) a registration."""
    registration = await db.get(Registration, registration_id)
    if registration is None:
        raise NotFoundError("Registration not found")
    await db.delete(registration)
    await db.commit()


async def get_user(db: AsyncSession, username: str) -> User | None:
    """Find a user by username."""
    return await db.scalar(select(User).where(User.username == username))


async def create_user(db: AsyncSession, username: str, hashed_password: str) -> User:
    """Save a new user; usernames must be unique."""
    user = User(username=username, hashed_password=hashed_password)
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        raise ConflictError("Username already exists") from error
    return user
