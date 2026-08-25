import pytest
from app.services import user_service

def test_database_error():
    with pytest.raises(Exception):
        user_service.get_user(-1)

def test_service_error():
    with pytest.raises(Exception):
        user_service.create_user('John Doe', 'johndoe@example.com', invalid_param='value')