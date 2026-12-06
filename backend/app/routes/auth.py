"""Authentication route definitions."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.settings import Settings, get_settings
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.auth import (
    AuthTokenData,
    ForgotPasswordRequest,
    GoogleAuthConfigData,
    GoogleAuthRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    UserSummary,
    VerifyEmailRequest,
)
from app.schemas.common import ApiResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=ApiResponse[AuthTokenData],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new customer account",
)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[AuthTokenData]:
    data = auth_service.register_user(db, payload, settings)
    return ApiResponse[AuthTokenData](
        success=True,
        message="Registration successful. Please complete your profile and verify your email.",
        data=data,
    )


@router.post(
    "/login",
    response_model=ApiResponse[AuthTokenData],
    summary="Login with email and password",
)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[AuthTokenData]:
    data = auth_service.authenticate_user(db, payload, settings)
    return ApiResponse[AuthTokenData](success=True, message="Login successful.", data=data)


@router.get(
    "/google/config",
    response_model=ApiResponse[GoogleAuthConfigData],
    summary="Check whether Google OAuth Sign-In is configured and get public client ID",
)
def google_auth_config(
    settings: Settings = Depends(get_settings),
) -> ApiResponse[GoogleAuthConfigData]:
    client_id = settings.GOOGLE_CLIENT_ID.strip() or None
    return ApiResponse[GoogleAuthConfigData](
        success=True,
        message="Google OAuth configuration fetched.",
        data=GoogleAuthConfigData(enabled=client_id is not None, client_id=client_id),
    )


@router.post(
    "/google",
    response_model=ApiResponse[AuthTokenData],
    summary="Authenticate via Google OAuth ID token",
)
def google_login(
    payload: GoogleAuthRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[AuthTokenData]:
    data = auth_service.authenticate_google_user(db, payload, settings)
    return ApiResponse[AuthTokenData](
        success=True,
        message="Google authentication successful.",
        data=data,
    )


@router.post(
    "/refresh",
    response_model=ApiResponse[AuthTokenData],
    summary="Refresh JWT access token",
)
def refresh_token(
    payload: RefreshTokenRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[AuthTokenData]:
    data = auth_service.refresh_access_token(db, payload.refresh_token, settings)
    return ApiResponse[AuthTokenData](success=True, message="Token refreshed.", data=data)


@router.post(
    "/logout",
    response_model=ApiResponse[None],
    summary="Logout current user session",
)
def logout(_current_user: User = Depends(get_current_user)) -> ApiResponse[None]:
    return ApiResponse[None](
        success=True,
        message="Logged out successfully. Clear client tokens.",
        data=None,
    )


@router.post(
    "/verify-email",
    response_model=ApiResponse[UserSummary],
    summary="Verify email using verification token",
)
def verify_email(
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[UserSummary]:
    user = auth_service.verify_email_token(db, payload.token)
    return ApiResponse[UserSummary](
        success=True,
        message="Email address verified successfully.",
        data=user,
    )


@router.post(
    "/resend-verification",
    response_model=ApiResponse[None],
    summary="Resend email verification link",
)
def resend_verification(
    payload: ResendVerificationRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[None]:
    auth_service.resend_verification(db, payload.email, settings)
    return ApiResponse[None](
        success=True,
        message="If an unverified account exists for this email, a verification link has been sent.",
        data=None,
    )


@router.post(
    "/forgot-password",
    response_model=ApiResponse[None],
    summary="Request password reset email",
)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[None]:
    auth_service.initiate_password_reset(db, payload.email, settings)
    return ApiResponse[None](
        success=True,
        message="If an account matches this email, password reset instructions have been sent.",
        data=None,
    )


@router.post(
    "/reset-password",
    response_model=ApiResponse[None],
    summary="Reset password with email token",
)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[None]:
    auth_service.complete_password_reset(db, payload.token, payload.new_password)
    return ApiResponse[None](
        success=True,
        message="Password has been reset successfully. You may now log in.",
        data=None,
    )
