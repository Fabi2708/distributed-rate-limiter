import pytest
from fastapi.testclient import TestClient
import os
from dotenv import load_dotenv

load_dotenv()

from app.main import app, storage

@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client

@pytest.fixture
def auth_headers():
    return {"X-API-Key": os.getenv("API_KEY")}

@pytest.fixture(autouse=True)
def reset_storage():
    storage.redis.flushdb()