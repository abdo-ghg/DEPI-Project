"""Shared test fixtures and sys.path configuration for pytest."""

import os
from pathlib import Path
import sys

# Ensure project root is on sys.path before any imports.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Signal to app.py not to auto-bootstrap during import (tests manage DB state).
os.environ["FINTECH_SKIP_BOOTSTRAP"] = "1"
# Point to an isolated in-memory-style test DB (file-based but separate from production).
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(ROOT / 'fintech_test.db').as_posix()}")

import pytest


@pytest.fixture(scope="session", autouse=True)
def test_db_setup():
    """Create tables and seed demo data once per test session using the test DB."""
    from src.db.session import init_db, seed_demo_data, SessionLocal, engine
    # Recreate all tables fresh for this test session
    from src.db.models import Base
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    yield
    # Dispose SQLAlchemy connection pool before unlinking on Windows
    engine.dispose()
    test_db = ROOT / "fintech_test.db"
    if test_db.exists():
        test_db.unlink(missing_ok=True)
