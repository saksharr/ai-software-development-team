import pytest
from fastapi.testclient import TestClient
from library_management_system.main import app

client = TestClient(app)

def test_get_books():
    response = client.get('/books')
    assert response.status_code == 200

def test_get_members():
    response = client.get('/members')
    assert response.status_code == 200

def test_add_book():
    book = {'title': 'Test Book', 'author': 'Test Author'}
    response = client.post('/books', json=book)
    assert response.status_code == 201

def test_add_member():
    member = {'name': 'Test Member', 'email': 'test@example.com'}
    response = client.post('/members', json=member)
    assert response.status_code == 201