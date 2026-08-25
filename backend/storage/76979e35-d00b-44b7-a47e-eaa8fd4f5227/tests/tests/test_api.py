import pytest
from fastapi.testclient import TestClient
from library_management_system.main import app

def test_get_books():
    client = TestClient(app)
    response = client.get('/books')
    assert response.status_code == 200

def test_get_members():
    client = TestClient(app)
    response = client.get('/members')
    assert response.status_code == 200

def test_add_book():
    client = TestClient(app)
    book = {'title': 'Test Book', 'author': 'Test Author'}
    response = client.post('/books', json=book)
    assert response.status_code == 201

def test_add_member():
    client = TestClient(app)
    member = {'name': 'Test Member', 'email': 'test@example.com'}
    response = client.post('/members', json=member)
    assert response.status_code == 201