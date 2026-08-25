import pytest
from fastapi.testclient import TestClient
from app.main import app

def test_get_book_api():
    # Arrange
    client = TestClient(app)
    book_id = 1
    # Act
    response = client.get(f'/books/{book_id}')
    # Assert
    assert response.status_code == 200

def test_get_book_api_invalid_id():
    # Arrange
    client = TestClient(app)
    book_id = 'invalid'
    # Act
    response = client.get(f'/books/{book_id}')
    # Assert
    assert response.status_code == 400