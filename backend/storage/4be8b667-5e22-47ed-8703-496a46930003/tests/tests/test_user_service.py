import pytest
from app.services.user_service import UserService
from app.repositories.user_repository import UserRepository
from app.schemas.user_schema import UserCreate
from app.models.user_model import User


def test_user_service_init():
    user_repository = UserRepository()
    user_service = UserService(user_repository)
    assert user_service.user_repository == user_repository


def test_user_service_create_user():
    user_repository = UserRepository()
    user_service = UserService(user_repository)
    user_data = UserCreate(name='John Doe', email='john@example.com')
    user = user_service.create_user(user_data)
    assert user.name == 'John Doe'
    assert user.email == 'john@example.com'


def test_user_service_create_user_empty_input():
    user_repository = UserRepository()
    user_service = UserService(user_repository)
    user_data = UserCreate(name='', email='')</n    assert user_service.create_user(user_data) is None


def test_user_service_create_user_invalid_input():
    user_repository = UserRepository()
    user_service = UserService(user_repository)
    user_data = UserCreate(name='John Doe', email='invalid_email')
    with pytest.raises(ValueError):
        user_service.create_user(user_data)