"""User and UserProfile ORM models."""
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.emergency import EmergencyRequest
    from app.models.engagement import Favourite, LoyaltyPoint, Notification, Review
    from app.models.payment import Payment


class User(TimestampMixin, Base):
    """Core authentication and account identity table."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('customer', 'admin')", name="ck_users_role"),
        CheckConstraint("auth_provider IN ('local', 'google')", name="ck_users_auth_provider"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone_number: Mapped[Optional[str]] = mapped_column(
        String(20), unique=True, index=True, nullable=True
    )
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    google_id: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True)
    auth_provider: Mapped[str] = mapped_column(String(30), default="local", nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="customer", index=True, nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_profile_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    email_verification_token: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email_verification_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    password_reset_token: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    password_reset_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    referral_code: Mapped[Optional[str]] = mapped_column(String(20), unique=True, nullable=True)
    referred_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    profile: Mapped[Optional["UserProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    bookings: Mapped[List["Booking"]] = relationship(
        back_populates="user", foreign_keys="Booking.user_id"
    )
    payments: Mapped[List["Payment"]] = relationship(back_populates="user")
    reviews: Mapped[List["Review"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    favourites: Mapped[List["Favourite"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    loyalty_transactions: Mapped[List["LoyaltyPoint"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    emergency_requests: Mapped[List["EmergencyRequest"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserProfile(TimestampMixin, Base):
    """Extended customer profile, driving licence, and rental preferences."""

    __tablename__ = "user_profiles"
    __table_args__ = (
        CheckConstraint(
            "loyalty_tier IN ('Silver', 'Gold', 'Platinum')",
            name="ck_user_profiles_loyalty_tier",
        ),
        CheckConstraint("total_loyalty_points >= 0", name="ck_user_profiles_points_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    residential_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    driving_licence_number: Mapped[Optional[str]] = mapped_column(
        String(50), unique=True, nullable=True
    )
    driving_licence_expiry: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    driving_licence_doc_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_licence_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    preferred_vehicle_category: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    preferred_fuel_type: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    preferred_rental_budget: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    preferred_transmission: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)

    loyalty_tier: Mapped[str] = mapped_column(String(20), default="Silver", nullable=False)
    total_loyalty_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="profile")
