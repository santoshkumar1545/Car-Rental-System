"""Booking and BookingStatusHistory ORM models."""
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base
from app.models.mixins import CreatedAtMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.agreement import RentalAgreement
    from app.models.emergency import EmergencyRequest
    from app.models.engagement import Review
    from app.models.inspection import Inspection
    from app.models.location import RentalLocation
    from app.models.payment import Invoice, Payment
    from app.models.pricing import Coupon
    from app.models.user import User
    from app.models.vehicle import Vehicle


class Booking(TimestampMixin, Base):
    """Customer vehicle reservation with pricing breakdown and status lifecycle."""

    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Pending', 'Confirmed', 'Active', 'Completed', 'Cancelled')",
            name="ck_bookings_status",
        ),
        CheckConstraint(
            "refund_status IN ('None', 'Pending', 'Processed', 'Failed')",
            name="ck_bookings_refund_status",
        ),
        CheckConstraint("return_datetime > pickup_datetime", name="ck_bookings_valid_window"),
        CheckConstraint("total_amount >= 0", name="ck_bookings_total_nonneg"),
        Index(
            "ix_bookings_vehicle_dates_status",
            "vehicle_id",
            "status",
            "pickup_datetime",
            "return_datetime",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_code: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    pickup_location_id: Mapped[int] = mapped_column(
        ForeignKey("rental_locations.id", ondelete="RESTRICT"), nullable=False
    )
    return_location_id: Mapped[int] = mapped_column(
        ForeignKey("rental_locations.id", ondelete="RESTRICT"), nullable=False
    )

    pickup_datetime: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )
    return_datetime: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )
    actual_return_datetime: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    driver_name: Mapped[str] = mapped_column(String(120), nullable=False)
    driver_phone: Mapped[str] = mapped_column(String(20), nullable=False)
    driver_licence_number: Mapped[str] = mapped_column(String(50), nullable=False)
    driver_licence_doc_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    insurance_selected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    insurance_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )

    base_rental_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    dynamic_pricing_adjustment: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    pricing_breakdown_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    coupon_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("coupons.id", ondelete="SET NULL"), nullable=True
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    loyalty_points_redeemed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    loyalty_discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    service_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    security_deposit: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    status: Mapped[str] = mapped_column(String(30), default="Pending", index=True, nullable=False)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    refund_status: Mapped[str] = mapped_column(String(30), default="None", nullable=False)
    extension_hours: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="bookings", foreign_keys=[user_id])
    vehicle: Mapped["Vehicle"] = relationship(back_populates="bookings")
    pickup_location: Mapped["RentalLocation"] = relationship(foreign_keys=[pickup_location_id])
    return_location: Mapped["RentalLocation"] = relationship(foreign_keys=[return_location_id])
    coupon: Mapped[Optional["Coupon"]] = relationship()

    status_history: Mapped[List["BookingStatusHistory"]] = relationship(
        back_populates="booking", cascade="all, delete-orphan"
    )
    payments: Mapped[List["Payment"]] = relationship(back_populates="booking")
    invoice: Mapped[Optional["Invoice"]] = relationship(back_populates="booking", uselist=False)
    agreement: Mapped[Optional["RentalAgreement"]] = relationship(
        back_populates="booking", uselist=False, cascade="all, delete-orphan"
    )
    inspections: Mapped[List["Inspection"]] = relationship(
        back_populates="booking", cascade="all, delete-orphan"
    )
    review: Mapped[Optional["Review"]] = relationship(
        back_populates="booking", uselist=False, cascade="all, delete-orphan"
    )
    emergency_requests: Mapped[List["EmergencyRequest"]] = relationship(
        back_populates="booking", cascade="all, delete-orphan"
    )


class BookingStatusHistory(CreatedAtMixin, Base):
    """Audit trail recording every status change on a booking."""

    __tablename__ = "booking_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    old_status: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    new_status: Mapped[str] = mapped_column(String(30), nullable=False)
    changed_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    remarks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    booking: Mapped["Booking"] = relationship(back_populates="status_history")
