from sqlalchemy.orm import Session

from app.features.users.repository import UserRepository


class UserService:
    def __init__(self, users: UserRepository, db: Session):
        self.users = users
        self.db = db

    def get(self, user_id: int):
        return self.users.get_by_id(user_id)
