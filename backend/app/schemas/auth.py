"""Pydantic schemas for authentication, registration, and token payloads."""
from datetime import datetime
import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def validate_strong_password(value: str) -> str:
    """Enforce baseline password complexity."""
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        raise ValueError("Password must include at least one letter and one number.")
    return value


def normalize_phone(value: str) -> str:
    """Strip spaces/dashes and validate phone format."""
    cleaned = re.sub(r"[\s\-()]", "", value.strip())
    if not re.fullmatch(r"\+?\d{10,15}", cleaned):
        raise ValueError("Phone number must contain 10 to 15 digits (optional + prefix).")
    return cleaned


class RegisterRequest(BaseModel):
    """Customer registration input payload."""

    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone_number: str = Field(..., min_length=10, max_length=20)
    password: str = Field(..., min_length=8, max_length=128)
    referral_code: Optional[str] = Field(default=None, max_length=20)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return v.strip()

    @field_validator("phone_number")
    @classmethod
    def check_phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        return validate_strong_password(v)


class LoginRequest(BaseModel):
    """Email and password login payload."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class GoogleAuthRequest(BaseModel):
    """Google OAuth ID token login payload."""

    id_token: str = Field(..., min_length=10)


class GoogleAuthConfigData(BaseModel):
    """Public Google OAuth configuration status for frontend discovery."""

    enabled: bool
    client_id: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    """Refresh token exchange payload."""

    refresh_token: str = Field(..., min_length=10)


class VerifyEmailRequest(BaseModel):
    """Email verification token submission."""

    token: str = Field(..., min_length=10)


class ResendVerificationRequest(BaseModel):
    """Resend verification email request."""

    email: EmailStr


class ForgotPasswordRequest(BaseModel):
    """Forgot password email trigger."""

    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Password reset using token and new password."""

    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_password(cls, v: str) -> str:
        return validate_strong_password(v)


class UserSummary(BaseModel):
    """Public-safe authenticated user summary (never exposes password_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    phone_number: Optional[str] = None
    role: str
    auth_provider: str
    is_active: bool
    is_email_verified: bool
    is_profile_completed: bool
    referral_code: Optional[str] = None
    created_at: datetime


class AuthTokenData(BaseModel):
    """JWT access and refresh token pair with user summary."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserSummary
