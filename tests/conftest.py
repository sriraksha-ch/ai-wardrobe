import pytest
import os
import sys
from pathlib import Path
from fastapi.testclient import TestClient

# Add project root and backend to python path
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / 'backend'))

from backend.app.main import app
from backend.app.database import Base, engine, SessionLocal
from backend.app.models.user import User

@pytest.fixture(scope="session")
def client():
    # Setup test DB tables
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c

@pytest.fixture
def auth_headers(client):
    # Register or login a test user
    email = "testuser@example.com"
    pwd = "securepassword123"
    r = client.post("/api/auth/register", json={
        "name": "Academic Test User",
        "email": email,
        "password": pwd
    })
    if r.status_code == 200:
        token = r.json()["access_token"]
    else:
        # If already exists, login
        r2 = client.post("/api/auth/login", json={"email": email, "password": pwd})
        token = r2.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
