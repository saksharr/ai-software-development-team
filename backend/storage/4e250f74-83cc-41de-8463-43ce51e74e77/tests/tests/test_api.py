import pytest
from fastapi.testclient import TestClient
from app.main import app

def test_health():
    client = TestClient(app)
    response = client.get('/health')
    assert response.status_code == 200

def test_get_user_api():
    client = TestClient(app)
    response = client.get('/users/1')
    assert response.status_code == 200