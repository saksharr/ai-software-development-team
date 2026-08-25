import pytest
from fastapi.testclient import TestClient
from app.main import app


def test_api_health_check():
    client = TestClient(app)
    response = client.get('/health')
    assert response.status_code == 200


def test_api_create_user():
    client = TestClient(app)
    user_data = {'name': 'John Doe', 'email': 'john@example.com'}
    response = client.post('/users/', json=user_data)
    assert response.status_code == 201


def test_api_create_user_empty_input():
    client = TestClient(app)
    user_data = {'name': '', 'email': ''}
    response = client.post('/users/', json=user_data)
    assert response.status_code == 400


def test_api_create_user_invalid_input():
    client = TestClient(app)
    user_data = {'name': 'John Doe', 'email': 'invalid_email'}
    response = client.post('/users/', json=user_data)
    assert response.status_code == 400