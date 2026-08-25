import pytest
from app.services import user_service

def test_empty_input():
    with pytest.raises(ValueError):
        user_service.create_user('', '')

def test_invalid_data():
    with pytest.raises(ValueError):
        user_service.create_user('John Doe', 'invalid-email')