"""EmergencyRequest ORM model."""
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.booking import Booking
    from app.models.user import User


class EmergencyRequest(TimestampMixin, Base):
    """Roadside assistance requests submitted during active rentals."""

    __tablename__ = "emergency_requests"
    __table_args__ = (
        CheckConstraint(
            "issue_type IN ('breakdown', 'accident', 'flat_tire', 'battery', 'fuel', 'other')",
            name="ck_emergency_issue_type",
        ),
        CheckConstraint(
            "status IN ('Open', 'Dispatched', 'Resolved', 'Cancelled')",
            name="ck_emergency_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False
    )

    issue_type: Mapped[str] = mapped_column(String(60), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    location_text: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="Open", index=True, nullable=False)
    assigned_responder: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    booking: Mapped["Booking"] = relationship(back_populates="emergency_requests")
    user: Mapped["User"] = relationship(back_populates="emergency_requests")
