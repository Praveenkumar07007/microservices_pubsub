#!/usr/bin/env python3
"""User Service main module."""
# Standard library imports
import os
import sys
from typing import Dict

# Setup Python path before other imports
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
SERVICE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, PROJECT_ROOT)  # For shared_utils
sys.path.insert(0, SERVICE_ROOT)  # For app module

# Third-party imports
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

# Local imports
from app.core.database import Base, engine
from app.routes import auth, google_auth, users
from app.config.settings import settings


app = FastAPI(title="User Service")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure session handling
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY
)

# Initialize database
Base.metadata.create_all(bind=engine)

# Register routes
app.include_router(
    auth.router,
    prefix="/api",
    tags=["auth"]
)
app.include_router(
    google_auth.router,
    prefix="/api",
    tags=["google-auth"]
)
app.include_router(
    users.router,
    prefix="/api",
    tags=["users"]
)


@app.get("/")
def root() -> Dict[str, str]:
    return {"message": "User Service is running!"}
