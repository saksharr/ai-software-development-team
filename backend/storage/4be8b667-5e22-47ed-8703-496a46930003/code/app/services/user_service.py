from typing import Optional
from app.repositories.user_repository import UserRepository
from app.schemas.user_schema import UserCreate
from app.models.user_model import User

class UserService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def create_user(self, user: UserCreate) -> Optional[User]:
        if not user:
            return None
        return self.user_repository.create_user(user)

    def get_users(self) -> list[User]:
        return self.user_repository.get_users()

    def get_user(self, user_id: int) -> Optional[User]:
        if not user_id:
            return None
        return self.user_repository.get_user(user_id)
