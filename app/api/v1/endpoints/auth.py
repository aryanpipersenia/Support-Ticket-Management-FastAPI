"""Authentication endpoints: register, login, token, current user, logout."""

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.common import Message
from app.schemas.user import UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new customer account",
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> User:
    return AuthService(db).register(payload)


@router.post("/login", response_model=TokenResponse, summary="Log in with email and password")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    service = AuthService(db)
    user = service.authenticate(payload.email, payload.password)
    return service.issue_token(user)


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="OAuth2-compatible token endpoint (used by the Swagger Authorize button)",
)
def login_for_swagger(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    # OAuth2PasswordRequestForm exposes the email in the ``username`` field.
    service = AuthService(db)
    user = service.authenticate(form_data.username, form_data.password)
    return service.issue_token(user)


@router.get("/me", response_model=UserRead, summary="Get the authenticated user's profile")
def read_current_user(current_user: User = Depends(get_current_active_user)) -> User:
    return current_user


@router.post(
    "/logout",
    response_model=Message,
    status_code=status.HTTP_200_OK,
    summary="Log out (client-side token invalidation)",
)
def logout(_: User = Depends(get_current_active_user)) -> Message:
    """Stateless JWT logout.

    Tokens are self-contained, so the server does not keep a session to
    destroy. The client simply discards the token. This endpoint exists so the
    API surface is explicit and could later host a token blocklist if needed.
    """
    return Message(detail="Logged out. Please discard your access token.")
