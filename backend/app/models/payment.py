"""Payment and Invoice ORM models."""
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base
from app.models.mixins import CreatedAtMixin, TimestampMixin, utc_now

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.user import User


class Payment(TimestampMixin, Base):
    """Payment gateway transactions (never stores raw card numbers or CVV)."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint(
            "payment_type IN ('booking', 'deposit', 'extension', 'refund')",
            name="ck_payments_type",
        ),
        CheckConstraint(
            "status IN ('Pending', 'Success', 'Failed', 'Refunded', 'Partially Refunded')",
            name="ck_payments_status",
        ),
        CheckConstraint("amount >= 0", name="ck_payments_amount_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )

    gateway: Mapped[str] = mapped_column(String(40), default="razorpay", nullable=False)
    gateway_order_id: Mapped[Optional[str]] = mapped_column(
        String(120), unique=True, nullable=True
    )
    gateway_payment_id: Mapped[Optional[str]] = mapped_column(
        String(120), unique=True, nullable=True
    )
    gateway_signature: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    transaction_id: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)

    payment_method: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    payment_type: Mapped[str] = mapped_column(String(30), default="booking", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="Pending", index=True, nullable=False)

    refund_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    refund_reference_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    failure_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    booking: Mapped["Booking"] = relationship(back_populates="payments")
    user: Mapped["User"] = relationship(back_populates="payments")


class Invoice(CreatedAtMixin, Base):
    """PDF invoice metadata linked to a booking and successful payment."""

    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invoice_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    payment_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("payments.id", ondelete="SET NULL"), nullable=True
    )

    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    pdf_file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    booking: Mapped["Booking"] = relationship(back_populates="invoice")
    payment: Mapped[Optional["Payment"]] = relationship()
