"""Application configuration loaded from environment variables."""
from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Central configuration settings for the DriveEase backend."""

    APP_NAME: str = "DriveEase"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    FRONTEND_URL: str = "http://localhost:5173"

    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # MySQL configuration (or optional DATABASE_URL override for local preview)
    DATABASE_URL: str = ""
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "driveease_db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_ECHO: bool = False

    # JWT Authentication
    JWT_SECRET_KEY: str = "dev-only-change-this-secret-key-at-least-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Token Expiry (minutes)
    EMAIL_VERIFICATION_EXPIRE_MINUTES: int = 1440
    PASSWORD_RESET_EXPIRE_MINUTES: int = 30

    # Google OAuth
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    # SMTP Email
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "noreply@driveease.local"

    # Uploads & Generated PDFs
    UPLOAD_DIR: str = "uploads"
    INVOICE_DIR: str = "invoices"
    MAX_UPLOAD_SIZE_MB: int = 5

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = False
    RATE_LIMIT_AUTH_MAX_REQUESTS: int = 20
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # Razorpay Payment Gateway (Test Mode)
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""

    # Weather API (Optional)
    OPENWEATHER_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=(str(BACKEND_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def database_url(self) -> str:
        """Construct the SQLAlchemy connection URI safely."""
        if self.DATABASE_URL.strip():
            return self.DATABASE_URL.strip()
        encoded_user = quote_plus(self.DB_USER)
        encoded_password = quote_plus(self.DB_PASSWORD)
        auth = f"{encoded_user}:{encoded_password}" if self.DB_PASSWORD else encoded_user
        return f"mysql+pymysql://{auth}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"

    @property
    def smtp_configured(self) -> bool:
        """Return True when SMTP host and credentials are configured."""
        return bool(self.SMTP_HOST and self.SMTP_USER and self.SMTP_PASSWORD)

    @property
    def razorpay_configured(self) -> bool:
        """Return True when Razorpay key ID and secret are configured."""
        return bool(self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_SECRET)

    @property
    def openweather_configured(self) -> bool:
        """Return True when OpenWeather API key is configured."""
        return bool(self.OPENWEATHER_API_KEY)

    def validate_production_security(self) -> None:
        """Reject insecure default secrets when running in production mode."""
        if self.APP_ENV.lower() == "production":
            if (
                "change-this" in self.JWT_SECRET_KEY
                or "replace_with" in self.JWT_SECRET_KEY
                or len(self.JWT_SECRET_KEY) < 32
            ):
                raise ValueError(
                    "JWT_SECRET_KEY must be set to a strong >=32-char secret in production."
                )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
