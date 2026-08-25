import pytest
from app.services.user_service import UserService
from app.repositories.user_repository import UserRepository
from app.schemas.user_schema import UserCreate
from app.models.user_model import User


def test_user_service_create_user_null_input():
    user_repository = UserRepository()
    user_service = UserService(user_repository)
    user_data = None
    assert user_service.create_user(user_data) is None


def test_user_service_create_user_empty_string_input():
    user_repository = UserRepository()
    user_service = UserService(user_repository)
    user_data = UserCreate(name='', email='')
    assert user_service.create_user(user_data) is None


def test_user_service_create_user_invalid_email_input():
    user_repository = UserRepository()
    user_service = UserService(user_repository)
    user_data = UserCreate(name='John Doe', email='invalid_email')
    with pytest.raises(ValueError):
        user_service.create_user(user_data)