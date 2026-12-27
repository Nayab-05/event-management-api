"""API endpoints and application entry point."""

import datetime as dt
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

import auth
import schemas
import services
from db import Base, engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create missing tables at startup and close connections at shutdown."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="Corporate Event Management API",
    description="Internal event and registration system for Acme Corp.",
    version="1.0.0",
    lifespan=lifespan,
)

# Reusable documentation for error responses.
NOT_FOUND = {404: {"description": "Event or registration not found"}}
CONFLICT = {409: {"description": "Business rule violated"}}
UNAUTHORIZED = {401: {"description": "Missing or invalid token"}}
LOGGED_IN = [Depends(auth.get_current_user)]


@app.exception_handler(services.NotFoundError)
async def not_found_handler(request: Request, error: services.NotFoundError):
    """Turn NotFoundError into a 404 response."""
    return JSONResponse({"detail": str(error)}, status.HTTP_404_NOT_FOUND)


@app.exception_handler(services.ConflictError)
async def conflict_handler(request: Request, error: services.ConflictError):
    """Turn ConflictError into a 409 response."""
    return JSONResponse({"detail": str(error)}, status.HTTP_409_CONFLICT)


@app.post("/auth/register", response_model=schemas.UserResponse, status_code=201,
          tags=["Auth"], responses=CONFLICT)
async def register_user(data: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    """Create an account."""
    return await services.create_user(db, data.username, auth.hash_password(data.password))


@app.post("/auth/login", response_model=schemas.Token, tags=["Auth"], responses=UNAUTHORIZED)
async def login(form: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    """Check username and password and return an access token."""
    user = await services.get_user(db, form.username.strip())
    if user is None or not auth.verify_password(form.password, user.hashed_password):
        raise HTTPException(401, "Wrong username or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return schemas.Token(access_token=auth.create_token(user.username))


@app.post("/events", response_model=schemas.EventResponse, status_code=201,
          tags=["Events"], dependencies=LOGGED_IN, responses=UNAUTHORIZED)
async def create_event(data: schemas.EventCreate, db: AsyncSession = Depends(get_db)):
    """Create a new event (login required)."""
    return await services.create_event(db, data)


@app.get("/events", response_model=list[schemas.EventResponse], tags=["Events"])
async def list_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    title: str | None = None,
    date: dt.date | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List events with pagination and optional title/date filters."""
    return await services.list_events(db, skip, limit, title, date)


@app.get("/events/{event_id}", response_model=schemas.EventResponse,
         tags=["Events"], responses=NOT_FOUND)
async def get_event(event_id: int, db: AsyncSession = Depends(get_db)):
    """Return one event."""
    return await services.get_event(db, event_id)


@app.put("/events/{event_id}", response_model=schemas.EventResponse, tags=["Events"],
         dependencies=LOGGED_IN, responses=UNAUTHORIZED | NOT_FOUND | CONFLICT)
async def update_event(event_id: int, data: schemas.EventCreate,
                       db: AsyncSession = Depends(get_db)):
    """Update an event (login required)."""
    return await services.update_event(db, event_id, data)


@app.delete("/events/{event_id}", status_code=204, tags=["Events"],
            dependencies=LOGGED_IN, responses=UNAUTHORIZED | NOT_FOUND)
async def delete_event(event_id: int, db: AsyncSession = Depends(get_db)):
    """Delete an event and its registrations (login required)."""
    await services.delete_event(db, event_id)


@app.post("/events/{event_id}/registrations", response_model=schemas.RegistrationResponse,
          status_code=201, tags=["Registrations"], responses=NOT_FOUND | CONFLICT)
async def register_for_event(event_id: int, data: schemas.RegistrationCreate,
                             db: AsyncSession = Depends(get_db)):
    """Register an employee for an event."""
    return await services.register(db, event_id, data)


@app.get("/events/{event_id}/registrations", tags=["Registrations"],
         response_model=list[schemas.RegistrationResponse], responses=NOT_FOUND)
async def list_registrations(
    event_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List the registrations of an event."""
    return await services.list_registrations(db, event_id, skip, limit)


@app.delete("/registrations/{registration_id}", status_code=204,
            tags=["Registrations"], responses=NOT_FOUND)
async def cancel_registration(registration_id: int, db: AsyncSession = Depends(get_db)):
    """Cancel a registration."""
    await services.cancel_registration(db, registration_id)
