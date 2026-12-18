from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, InvalidCredentials
from app.core.security import create_access_token, hash_password, verify_password
from app.features.auth.schemas import RegisterRequest
from app.features.organizations.service import OrganizationService
from app.features.users.models import User
from app.features.users.repository import UserRepository


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        db: Session,
        organizations: OrganizationService,
    ):
        self.users = users
        self.db = db
        self.organizations = organizations

    def register(self, data: RegisterRequest) -> User:
        if self.users.get_by_username(data.username):
            raise ConflictError("Username is already registered")
        if self.users.get_by_email(data.email):
            raise ConflictError("Email is already registered")

        user = self.users.create(
            User(
                username=data.username,
                email=data.email,
                hashed_password=hash_password(data.password),
            )
        )
        self.db.flush()
        self.organizations.bootstrap_for_user(user.id, user.username)
        self.db.commit()
        self.db.refresh(user)
        return user

    def authenticate(self, username: str, password: str) -> str:
        user = self.users.get_by_username(username)
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentials("Invalid username or password")
        if not user.is_active:
            raise InvalidCredentials("Invalid username or password")
        return create_access_token(user.id)
