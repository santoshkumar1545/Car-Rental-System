"""Password hashing, cryptographic token helpers, and RFC 7519 HS256 JWT utilities."""
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import re
import secrets
from typing import Any, Dict

import bcrypt

from app.config.settings import Settings


class TokenValidationError(ValueError):
    """Raised when a JWT is invalid, expired, or of the wrong type."""


_HMAC_ALGORITHMS = {
    "HS256": hashlib.sha256,
    "HS384": hashlib.sha384,
    "HS512": hashlib.sha512,
}


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not password_hash:
        return False
    return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))


def generate_secure_token() -> str:
    """Generate a cryptographically secure URL-safe random token."""
    return secrets.token_urlsafe(32)


def hash_token(raw_token: str) -> str:
    """Return SHA-256 hex digest of a verification or reset token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_referral_code(full_name: str) -> str:
    """Create a short readable referral code."""
    prefix = re.sub(r"[^A-Z]", "", full_name.upper())[:4] or "DRVE"
    suffix = secrets.token_hex(3).upper()
    return f"{prefix}{suffix}"


def _build_jwt(
    subject: int,
    role: str,
    token_type: str,
    expires_delta: timedelta,
    settings: Settings,
) -> str:
    digest_mod = _HMAC_ALGORITHMS.get(settings.JWT_ALGORITHM)
    if digest_mod is None:
        raise ValueError(f"Unsupported JWT algorithm: {settings.JWT_ALGORITHM}")

    now = datetime.now(timezone.utc)
    header = {"alg": settings.JWT_ALGORITHM, "typ": "JWT"}
    payload: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "jti": secrets.token_hex(12),
    }

    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature = hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        signing_input,
        digest_mod,
    ).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def create_access_token(user_id: int, role: str, settings: Settings) -> str:
    """Create a signed short-lived JWT access token."""
    return _build_jwt(
        subject=user_id,
        role=role,
        token_type="access",
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        settings=settings,
    )


def create_refresh_token(user_id: int, role: str, settings: Settings) -> str:
    """Create a signed long-lived JWT refresh token."""
    return _build_jwt(
        subject=user_id,
        role=role,
        token_type="refresh",
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        settings=settings,
    )


def decode_token(
    token: str,
    settings: Settings,
    expected_type: str = "access",
) -> Dict[str, Any]:
    """Decode and validate an HMAC-signed JWT token's signature, expiry, and type."""
    digest_mod = _HMAC_ALGORITHMS.get(settings.JWT_ALGORITHM)
    if digest_mod is None:
        raise TokenValidationError("Unsupported JWT algorithm.")

    parts = token.split(".")
    if len(parts) != 3:
        raise TokenValidationError("Invalid authentication token.")

    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        if header.get("alg") != settings.JWT_ALGORITHM:
            raise TokenValidationError("Token algorithm mismatch.")

        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(
            settings.JWT_SECRET_KEY.encode("utf-8"),
            signing_input,
            digest_mod,
        ).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            raise TokenValidationError("Invalid authentication token.")

        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except TokenValidationError:
        raise
    except Exception as exc:
        raise TokenValidationError("Invalid authentication token.") from exc

    exp = payload.get("exp")
    if not isinstance(exp, (int, float)) or int(datetime.now(timezone.utc).timestamp()) >= exp:
        raise TokenValidationError("Token has expired.")

    if payload.get("type") != expected_type:
        raise TokenValidationError(f"Expected {expected_type} token.")
    if not payload.get("sub"):
        raise TokenValidationError("Token missing subject claim.")
    return payload
