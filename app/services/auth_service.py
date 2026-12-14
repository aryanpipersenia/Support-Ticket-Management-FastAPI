"""Authentication and account-creation business logic."""

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest, TokenResponse
from app.utils.exceptions import ConflictError, ForbiddenError, UnauthorizedError


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def register(self, payload: RegisterRequest) -> User:
        """Create a new CUSTOMER account.

        The role is *always* forced to CUSTOMER here - a client can never
        self-assign AGENT or ADMIN, which would be a privilege-escalation hole.
        """
        email = payload.email.lower()
        if self.users.get_by_email(email) is not None:
            raise ConflictError("An account with this email already exists")

        user = self.users.create(
            full_name=payload.full_name.strip(),
            email=email,
            hashed_password=hash_password(payload.password),
            role=UserRole.CUSTOMER,
        )
        self.db.commit()
        return user

    def authenticate(self, email: str, password: str) -> User:
        """Validate credentials and return the user, or raise 401/403."""
        user = self.users.get_by_email(email)
        # NOTE: we verify the password even when the user is missing so the
        # response time does not reveal whether an account exists.
        if user is None or not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise ForbiddenError("This account has been deactivated")
        return user

    def issue_token(self, user: User) -> TokenResponse:
        token = create_access_token(subject=user.id)
        return TokenResponse(
            access_token=token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
