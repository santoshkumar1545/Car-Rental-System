"""Authentication business logic service."""
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.models.user import User, UserProfile
from app.schemas.auth import (
    AuthTokenData,
    GoogleAuthRequest,
    LoginRequest,
    RegisterRequest,
    UserSummary,
)
from app.services.email_service import send_password_reset_email, send_verification_email
from app.utils.security import (
    TokenValidationError,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_referral_code,
    generate_secure_token,
    hash_password,
    hash_token,
    verify_password,
)


def _issue_tokens_for_user(user: User, settings: Settings) -> AuthTokenData:
    access_token = create_access_token(user.id, user.role, settings)
    refresh_token = create_refresh_token(user.id, user.role, settings)
    return AuthTokenData(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserSummary.model_validate(user),
    )


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def register_user(db: Session, payload: RegisterRequest, settings: Settings) -> AuthTokenData:
    """Register a new customer, create empty profile, and trigger email verification."""
    normalized_email = payload.email.lower().strip()

    existing_email = db.execute(
        select(User).where(User.email == normalized_email)
    ).scalar_one_or_none()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    existing_phone = db.execute(
        select(User).where(User.phone_number == payload.phone_number)
    ).scalar_one_or_none()
    if existing_phone:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this phone number already exists.",
        )

    referrer_id: Optional[int] = None
    if payload.referral_code:
        referrer = db.execute(
            select(User).where(User.referral_code == payload.referral_code.strip().upper())
        ).scalar_one_or_none()
        if referrer is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid referral code.",
            )
        referrer_id = referrer.id

    raw_verification_token = generate_secure_token()
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES
    )

    user = User(
        full_name=payload.full_name,
        email=normalized_email,
        phone_number=payload.phone_number,
        password_hash=hash_password(payload.password),
        auth_provider="local",
        role="customer",
        is_active=True,
        is_email_verified=False,
        is_profile_completed=False,
        email_verification_token=hash_token(raw_verification_token),
        email_verification_expires_at=expires_at,
        referral_code=generate_referral_code(payload.full_name),
        referred_by_user_id=referrer_id,
    )
    db.add(user)
    db.flush()

    db.add(UserProfile(user_id=user.id))
    db.commit()
    db.refresh(user)

    send_verification_email(user.email, user.full_name, raw_verification_token, settings)
    return _issue_tokens_for_user(user, settings)


def authenticate_user(db: Session, payload: LoginRequest, settings: Settings) -> AuthTokenData:
    """Authenticate local user credentials and return JWT token pair."""
    normalized_email = payload.email.lower().strip()
    user = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()

    if user is None or not user.password_hash or not verify_password(
        payload.password, user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact support.",
        )

    return _issue_tokens_for_user(user, settings)


def verify_google_id_token(id_token: str, settings: Settings) -> dict:
    """Validate a Google OAuth ID token against Google's tokeninfo endpoint."""
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured on this server.",
        )

    try:
        response = httpx.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": id_token},
            timeout=10.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to verify Google token with identity provider.",
        ) from exc

    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google ID token.",
        )

    token_info = response.json()
    if token_info.get("aud") != settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token audience mismatch.",
        )
    if str(token_info.get("email_verified")).lower() != "true":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account email is not verified.",
        )
    return token_info


def authenticate_google_user(
    db: Session, payload: GoogleAuthRequest, settings: Settings
) -> AuthTokenData:
    """Sign in or register a user via verified Google OAuth token."""
    info = verify_google_id_token(payload.id_token, settings)
    google_sub = str(info["sub"])
    email = str(info["email"]).lower().strip()
    full_name = str(info.get("name") or email.split("@")[0]).strip()

    user = db.execute(select(User).where(User.google_id == google_sub)).scalar_one_or_none()
    if user is None:
        user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if user is not None:
            user.google_id = google_sub
            user.is_email_verified = True
        else:
            user = User(
                full_name=full_name,
                email=email,
                google_id=google_sub,
                auth_provider="google",
                role="customer",
                is_active=True,
                is_email_verified=True,
                is_profile_completed=False,
                referral_code=generate_referral_code(full_name),
            )
            db.add(user)
            db.flush()
            db.add(UserProfile(user_id=user.id))
        db.commit()
        db.refresh(user)

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated.",
        )

    return _issue_tokens_for_user(user, settings)


def refresh_access_token(db: Session, refresh_token: str, settings: Settings) -> AuthTokenData:
    """Exchange a valid refresh token for a fresh token pair."""
    try:
        claims = decode_token(refresh_token, settings, expected_type="refresh")
        user_id = int(claims["sub"])
    except (TokenValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )
    return _issue_tokens_for_user(user, settings)


def verify_email_token(db: Session, raw_token: str) -> UserSummary:
    """Validate an email verification token and mark user email as verified."""
    token_digest = hash_token(raw_token.strip())
    user = db.execute(
        select(User).where(User.email_verification_token == token_digest)
    ).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email verification token.",
        )

    expires_at = _ensure_utc(user.email_verification_expires_at)
    if expires_at is None or expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email verification token has expired.",
        )

    user.is_email_verified = True
    user.email_verification_token = None
    user.email_verification_expires_at = None
    db.commit()
    db.refresh(user)
    return UserSummary.model_validate(user)


def resend_verification(db: Session, email: str, settings: Settings) -> None:
    """Generate a fresh verification token and email it if account exists and is unverified."""
    user = db.execute(
        select(User).where(User.email == email.lower().strip())
    ).scalar_one_or_none()
    if user is None or user.is_email_verified:
        return

    raw_token = generate_secure_token()
    user.email_verification_token = hash_token(raw_token)
    user.email_verification_expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.EMAIL_VERIFICATION_EXPIRE_MINUTES
    )
    db.commit()
    send_verification_email(user.email, user.full_name, raw_token, settings)


def initiate_password_reset(db: Session, email: str, settings: Settings) -> None:
    """Generate a password reset token and email reset link without leaking account existence."""
    user = db.execute(
        select(User).where(User.email == email.lower().strip())
    ).scalar_one_or_none()
    if user is None or not user.is_active:
        return

    raw_token = generate_secure_token()
    user.password_reset_token = hash_token(raw_token)
    user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES
    )
    db.commit()
    send_password_reset_email(user.email, user.full_name, raw_token, settings)


def complete_password_reset(db: Session, raw_token: str, new_password: str) -> None:
    """Verify password reset token and securely update password hash."""
    token_digest = hash_token(raw_token.strip())
    user = db.execute(
        select(User).where(User.password_reset_token == token_digest)
    ).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid password reset token.",
        )

    expires_at = _ensure_utc(user.password_reset_expires_at)
    if expires_at is None or expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired.",
        )

    user.password_hash = hash_password(new_password)
    user.password_reset_token = None
    user.password_reset_expires_at = None
    db.commit()
