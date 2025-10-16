# =====================================================================
# FILE: tests/conftest.py
# =====================================================================

import os
import sys
import pytest
from fastapi.testclient import TestClient

# 🔥 Add project root to sys.path BEFORE importing app
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app.main import app
from app.core.deps import get_current_user


@pytest.fixture(scope="session")
def client():
    """Fixture to provide a test client for FastAPI."""
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def override_auth_dependency():
    """Automatically override authentication for tests."""
    def fake_user():
        return {"id": 1, "username": "tester", "role": "admin"}
    app.dependency_overrides[get_current_user] = fake_user


@pytest.fixture
def auth_header():
    """Return fake Authorization header for endpoints that need it."""
    return {"Authorization": "Bearer faketoken"}
