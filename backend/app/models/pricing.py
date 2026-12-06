"""PricingRule and Coupon ORM models."""
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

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
    from app.models.vehicle import VehicleCategory


class PricingRule(TimestampMixin, Base):
    """Configurable dynamic pricing rules managed by administrators."""

    __tablename__ = "pricing_rules"
    __table_args__ = (
        CheckConstraint(
            "rule_type IN ('weekend', 'holiday', 'seasonal', 'high_demand', 'long_duration', 'early_bird')",
            name="ck_pricing_rules_type",
        ),
        CheckConstraint("multiplier > 0", name="ck_pricing_rules_multiplier_pos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    rule_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    category_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("vehicle_categories.id", ondelete="SET NULL"), nullable=True
    )

    multiplier: Mapped[Decimal] = mapped_column(
        Numeric(5, 3), default=Decimal("1.000"), nullable=False
    )
    flat_adjustment: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    min_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    min_advance_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    category: Mapped[Optional["VehicleCategory"]] = relationship(back_populates="pricing_rules")


class Coupon(TimestampMixin, Base):
    """Promotional discount codes and usage tracking."""

    __tablename__ = "coupons"
    __table_args__ = (
        CheckConstraint("discount_type IN ('percentage', 'flat')", name="ck_coupons_type"),
        CheckConstraint("discount_value > 0", name="ck_coupons_value_pos"),
        CheckConstraint("used_count >= 0", name="ck_coupons_used_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    discount_type: Mapped[str] = mapped_column(String(20), nullable=False)
    discount_value: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    min_booking_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    max_discount_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    usage_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    used_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
