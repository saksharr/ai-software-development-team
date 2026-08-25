import pytest
from fastapi.testclient import TestClient
from main import app

def test_internal_server_error():
    client = TestClient(app)
    response = client.get('/hello/invalid')
    assert response.status_code == 500