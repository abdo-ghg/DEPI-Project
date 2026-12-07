"""CORS configuration for browser frontends calling the FastAPI backend."""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

DEFAULT_ORIGINS = "http://localhost:3100,http://localhost:3000,http://127.0.0.1:3100,http://127.0.0.1:3000"


def install_cors(app: FastAPI) -> None:
    """Attach CORSMiddleware to an existing FastAPI app."""
    origins = [
        origin.strip()
        for origin in os.getenv("SANAD_ALLOWED_ORIGINS", DEFAULT_ORIGINS).split(",")
        if origin.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"],
    )
