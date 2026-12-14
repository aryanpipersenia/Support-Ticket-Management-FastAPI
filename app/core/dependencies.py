"""Reusable FastAPI dependencies: current user resolution and role guards."""

from collections.abc import Callable

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.utils.exceptions import ForbiddenError, UnauthorizedError

# ``tokenUrl`` powers the Swagger "Authorize" button; it points at the
# OAuth2-compatible token endpoint defined in the auth router.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/token")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Decode the bearer token and load the corresponding user.

    Raises 401 for any problem with the token (missing, malformed, expired,
    unknown subject) so the client knows to re-authenticate.
    """
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Token has expired")
    except jwt.PyJWTError:
        raise UnauthorizedError("Could not validate credentials")

    subject = payload.get("sub")
    if subject is None:
        raise UnauthorizedError("Could not validate credentials")

    try:
        user_id = int(subject)
    except (TypeError, ValueError):
        raise UnauthorizedError("Could not validate credentials")

    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise UnauthorizedError("Could not validate credentials")
    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Reject deactivated accounts even if they hold a valid token."""
    if not current_user.is_active:
        raise ForbiddenError("This account has been deactivated")
    return current_user


def require_roles(*roles: UserRole) -> Callable[[User], User]:
    """Dependency factory enforcing role-based access control.

    Usage: ``Depends(require_roles(UserRole.ADMIN))``. Authorization is always
    enforced server-side - never trusted from the client.
    """
    allowed = set(roles)

    def _checker(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in allowed:
            raise ForbiddenError("You do not have permission to perform this action")
        return current_user

    return _checker
