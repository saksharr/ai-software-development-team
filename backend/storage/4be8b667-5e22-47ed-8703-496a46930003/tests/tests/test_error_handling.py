import pytest
from app.services.user_service import UserService
from app.repositories.user_repository import UserRepository
from app.schemas.user_schema import UserCreate
from app.models.user_model import User


def test_user_service_create_user_database_error():
    user_repository = UserRepository()
    user_service = UserService(user_repository)
    user_data = UserCreate(name='John Doe', email='john@example.com')
    with pytest.raises(Exception):
        user_service.create_user(user_data)


def test_user_service_create_user_validation_error():
    user_repository = UserRepository()
    user_service = UserService(user_repository)
    user_data = UserCreate(name='', email='')
    with pytest.raises(ValueError):
        user_service.create_user(user_data)