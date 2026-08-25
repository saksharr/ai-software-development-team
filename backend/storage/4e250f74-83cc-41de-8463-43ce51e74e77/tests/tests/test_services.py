import pytest
from app.services import user_service

def test_get_user():
    user = user_service.get_user(1)
    assert user is not None

def test_create_user():
    user = user_service.create_user('John Doe', 'johndoe@example.com')
    assert user is not None